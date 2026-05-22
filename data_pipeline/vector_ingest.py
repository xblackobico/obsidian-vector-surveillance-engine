# ============================================================
# vector_ingest.py — Data Ingestion Layer
# ============================================================
from __future__ import annotations

import datetime as dt
import io
import json
import time
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

from api.activity import log_activity
from configs.settings import (
    BASE_DIR,
    FRED_SERIES,
    FUNDAMENTAL_LIMIT,
    HTTP_USER_AGENT,
    METADATA_LIMIT,
    PRICE_BATCH_SIZE,
    PRICE_HISTORY_INTERVAL,
    PRICE_HISTORY_PERIOD,
)
from data_pipeline.vector_universe import get_universe_df
from database.vector_database import get_connection, init_db

COUNTRY_MAPPING_PATH = Path(BASE_DIR) / 'configs' / 'country_region_mapping.json'


def _load_country_mapping() -> dict:
    try:
        return json.loads(COUNTRY_MAPPING_PATH.read_text(encoding='utf-8'))
    except Exception:
        return {'countries': {}}


def _normalize_text(value) -> str:
    return str(value or '').strip()


def infer_asset_class(ticker: str, company_name: str | None = None, source: str | None = None, info: dict | None = None, existing: str | None = None) -> str:
    if existing and str(existing).strip():
        return str(existing).strip()
    info = info or {}
    ticker = str(ticker or '').upper()
    text = f"{_normalize_text(company_name)} {_normalize_text(source)} {_normalize_text(info.get('longName'))} {_normalize_text(info.get('shortName'))} {_normalize_text(info.get('category'))} {_normalize_text(info.get('fundFamily'))}".lower()
    quote_type = _normalize_text(info.get('quoteType') or info.get('quote_type') or info.get('instrumentType') or info.get('typeDisp')).lower()

    if any(key in quote_type for key in ('etf', 'etn')) or ' exchange traded fund' in text or ' etf' in text or ' etn' in text:
        return 'ETF'
    if 'closed-end' in text or 'closed end' in text or 'closed-end fund' in text:
        return 'Closed-End Fund'
    if 'mutual fund' in text or quote_type in {'mutualfund', 'mutual fund'}:
        return 'Mutual Fund'
    if 'real estate investment trust' in text or ' reit' in text or quote_type == 'reit':
        return 'REIT'
    if 'adr' in text or 'ads' in text or 'depositary receipt' in text or 'depositary shares' in text:
        return 'ADR'
    if 'preferred' in text or ticker.endswith('-P') or '.PR' in ticker or '-PR' in ticker:
        return 'Preferred Stock'
    if 'trust' in text and quote_type in {'trust', 'fund', 'etn'}:
        return 'Trust / ETN'
    if quote_type in {'index', 'index fund'}:
        return 'Index Product'
    return 'Common Stock'


def _apply_country_mapping(country: str | None) -> tuple[str | None, str | None]:
    mapping = _load_country_mapping().get('countries', {})
    if not country:
        return None, None
    entry = mapping.get(country, {})
    return entry.get('region'), entry.get('development_class')


def _iter_batches(items: list[str], size: int):
    size = max(1, int(size or 1))
    for idx in range(0, len(items), size):
        yield items[idx: idx + size]


def seed_stocks_master(universe_df: pd.DataFrame) -> None:
    conn = get_connection(); cur = conn.cursor()
    rows = []
    for _, row in universe_df.fillna('').iterrows():
        ticker = str(row.get('ticker', '')).upper()
        company_name = row.get('company_name') or None
        source = row.get('source') or None
        asset_class = infer_asset_class(ticker, company_name, source, existing=row.get('asset_class'))
        rows.append((
            ticker,
            company_name,
            row.get('sector') or None,
            row.get('industry') or None,
            None,
            row.get('country') or None,
            row.get('region') or None,
            row.get('development_class') or None,
            asset_class,
            row.get('website_url') or None,
            row.get('exchange') or None,
            source,
            1,
        ))
    cur.executemany(
        '''
        INSERT INTO stocks_master (
            ticker, company_name, sector, industry, market_cap, country, region,
            development_class, asset_class, website_url, exchange, source, is_active
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(ticker) DO UPDATE SET
            company_name=COALESCE(excluded.company_name, stocks_master.company_name),
            sector=COALESCE(excluded.sector, stocks_master.sector),
            industry=COALESCE(excluded.industry, stocks_master.industry),
            country=COALESCE(excluded.country, stocks_master.country),
            region=COALESCE(excluded.region, stocks_master.region),
            development_class=COALESCE(excluded.development_class, stocks_master.development_class),
            asset_class=COALESCE(excluded.asset_class, stocks_master.asset_class),
            website_url=COALESCE(excluded.website_url, stocks_master.website_url),
            exchange=COALESCE(excluded.exchange, stocks_master.exchange),
            source=COALESCE(excluded.source, stocks_master.source),
            is_active=1
        ''',
        rows,
    )
    conn.commit(); conn.close()


def backfill_security_classification() -> None:
    conn = get_connection(); cur = conn.cursor()
    rows = cur.execute('SELECT ticker, company_name, source, asset_class, country FROM stocks_master').fetchall()
    updates = []
    for row in rows:
        region, development = _apply_country_mapping(row['country'])
        asset_class = infer_asset_class(row['ticker'], row['company_name'], row['source'], existing=row['asset_class'])
        updates.append((asset_class, region, development, row['ticker']))
    cur.executemany(
        '''
        UPDATE stocks_master
           SET asset_class = COALESCE(?, asset_class),
               region = COALESCE(?, region),
               development_class = COALESCE(?, development_class)
         WHERE ticker = ?
        ''',
        updates,
    )
    conn.commit(); conn.close()


def enrich_company_metadata(tickers: list[str]) -> None:
    if not tickers:
        return
    conn = get_connection(); cur = conn.cursor()
    target = min(len(tickers), METADATA_LIMIT)
    for idx, ticker in enumerate(tickers[:target], start=1):
        try:
            info = yf.Ticker(ticker).info or {}
            market_cap = info.get('marketCap')
            website = info.get('website') or info.get('website_url')
            sector = info.get('sector')
            industry = info.get('industry')
            country = info.get('country')
            exchange = info.get('exchange') or info.get('fullExchangeName')
            company_name = info.get('shortName') or info.get('longName')
            asset_class = infer_asset_class(ticker, company_name, source=None, info=info)
            region, development_class = _apply_country_mapping(country)
            cur.execute(
                '''
                UPDATE stocks_master
                   SET company_name = COALESCE(?, company_name),
                       sector = COALESCE(?, sector),
                       industry = COALESCE(?, industry),
                       market_cap = COALESCE(?, market_cap),
                       country = COALESCE(?, country),
                       region = COALESCE(?, region),
                       development_class = COALESCE(?, development_class),
                       website_url = COALESCE(?, website_url),
                       exchange = COALESCE(?, exchange),
                       asset_class = COALESCE(?, asset_class)
                 WHERE ticker = ?
                ''',
                (company_name, sector, industry, market_cap, country, region, development_class, website, exchange, asset_class, ticker),
            )
        except Exception as exc:
            print(f"  [WARN] metadata {ticker}: {exc}")
        if idx % 200 == 0 or idx == target:
            print(f"[vector_ingest] metadata enriched: {idx}/{target}")
            conn.commit()
    conn.commit(); conn.close()


def _extract_single_ticker_frame(frame: pd.DataFrame, ticker: str) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame()
    work = frame.copy()
    if isinstance(work.columns, pd.MultiIndex):
        level0 = set(map(str, work.columns.get_level_values(0)))
        level1 = set(map(str, work.columns.get_level_values(1)))
        if ticker in level0:
            work = work[ticker]
        elif ticker in level1:
            work = work.xs(ticker, axis=1, level=1)
        else:
            return pd.DataFrame()
    if work.empty:
        return pd.DataFrame()
    work = work.reset_index()
    date_col = next((col for col in work.columns if str(col).lower() in {'date', 'datetime'}), None)
    if date_col is None:
        return pd.DataFrame()
    work = work.rename(columns={date_col: 'Date'})
    return work


def _rows_from_history(ticker: str, frame: pd.DataFrame) -> list[tuple]:
    work = _extract_single_ticker_frame(frame, ticker)
    if work.empty:
        return []
    rows = []
    for _, row in work.iterrows():
        date_val = row.get('Date')
        if pd.isna(date_val):
            continue
        date_str = pd.Timestamp(date_val).date().isoformat()
        open_v = pd.to_numeric(row.get('Open'), errors='coerce')
        high_v = pd.to_numeric(row.get('High'), errors='coerce')
        low_v = pd.to_numeric(row.get('Low'), errors='coerce')
        close_v = pd.to_numeric(row.get('Close'), errors='coerce')
        vol_v = pd.to_numeric(row.get('Volume'), errors='coerce')
        adj_v = pd.to_numeric(row.get('Adj Close'), errors='coerce') if 'Adj Close' in work.columns else pd.to_numeric(row.get('Adj Close'), errors='coerce')
        if pd.isna(close_v):
            continue
        rows.append((
            ticker,
            date_str,
            float(open_v) if pd.notna(open_v) else None,
            float(high_v) if pd.notna(high_v) else None,
            float(low_v) if pd.notna(low_v) else None,
            float(close_v) if pd.notna(close_v) else None,
            int(vol_v) if pd.notna(vol_v) else None,
            float(adj_v) if pd.notna(adj_v) else None,
        ))
    return rows


def _download_batch(tickers: list[str]) -> dict[str, list[tuple]]:
    joined = ' '.join(tickers)
    frame = yf.download(
        joined,
        period=PRICE_HISTORY_PERIOD,
        interval=PRICE_HISTORY_INTERVAL,
        progress=False,
        auto_adjust=False,
        group_by='ticker',
        threads=True,
    )
    results: dict[str, list[tuple]] = {}
    for ticker in tickers:
        rows = _rows_from_history(ticker, frame)
        if rows:
            results[ticker] = rows
    return results


def ingest_price_history(tickers: list[str]) -> list[str]:
    conn = get_connection(); cur = conn.cursor()
    fetched_tickers: list[str] = []
    total_rows = 0
    for batch_index, batch in enumerate(_iter_batches(tickers, PRICE_BATCH_SIZE), start=1):
        batch_results: dict[str, list[tuple]] = {}
        try:
            batch_results = _download_batch(batch)
        except Exception as exc:
            print(f"  [WARN] batch prices {batch_index}: {exc}")
        missing = [ticker for ticker in batch if ticker not in batch_results]
        for ticker in missing:
            for attempt in range(2):
                try:
                    single = yf.download(ticker, period=PRICE_HISTORY_PERIOD, interval=PRICE_HISTORY_INTERVAL, progress=False, auto_adjust=False, threads=False)
                    rows = _rows_from_history(ticker, single)
                    if rows:
                        batch_results[ticker] = rows
                        break
                except Exception as exc:
                    if attempt == 1:
                        print(f"  [WARN] prices {ticker}: {exc}")
                    time.sleep(0.35)
        payload = []
        for ticker, rows in batch_results.items():
            payload.extend(rows)
            fetched_tickers.append(ticker)
        if payload:
            cur.executemany(
                '''
                INSERT OR REPLACE INTO price_history (ticker, date, open, high, low, close, volume, adj_close)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''',
                payload,
            )
            total_rows += len(payload)
            conn.commit()
        print(f"[vector_ingest] price batches: {batch_index} | covered {len(batch_results)}/{len(batch)} | cumulative tickers {len(fetched_tickers)}/{len(tickers)}")
    coverage_pct = round((len(set(fetched_tickers)) / len(tickers) * 100), 2) if tickers else 0.0
    print(f"[vector_ingest] price coverage: {len(set(fetched_tickers))}/{len(tickers)} tickers ({coverage_pct}%) | rows={total_rows}")
    log_activity(event_type='system', action='price_ingest_completed', page_source='scheduler', entity_type='pipeline_phase', title='Price ingestion coverage', new_value={'covered_tickers': len(set(fetched_tickers)), 'requested_tickers': len(tickers), 'coverage_pct': coverage_pct, 'rows_written': total_rows})
    conn.close()
    return list(dict.fromkeys(fetched_tickers))


def ingest_fundamentals(tickers: list[str]) -> None:
    conn = get_connection(); cur = conn.cursor()
    today = dt.date.today().isoformat()
    target = min(len(tickers), FUNDAMENTAL_LIMIT)
    for idx, ticker in enumerate(tickers[:target], start=1):
        try:
            info = yf.Ticker(ticker).info or {}

            def safe(key):
                val = info.get(key)
                try:
                    return None if val is None else float(val)
                except Exception:
                    return None

            cur.execute(
                """
                INSERT OR REPLACE INTO fundamentals (
                    ticker, fetch_date, pe_ratio, pb_ratio, ev_ebitda,
                    revenue, revenue_growth, earnings_growth,
                    gross_margin, operating_margin, net_margin,
                    roe, debt_to_equity, current_ratio,
                    free_cash_flow, eps_ttm, dividend_yield
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    ticker, today,
                    safe('trailingPE'), safe('priceToBook'), safe('enterpriseToEbitda'),
                    safe('totalRevenue'), safe('revenueGrowth'), safe('earningsGrowth'),
                    safe('grossMargins'), safe('operatingMargins'), safe('profitMargins'),
                    safe('returnOnEquity'), safe('debtToEquity'), safe('currentRatio'),
                    safe('freeCashflow'), safe('trailingEps'), safe('dividendYield'),
                ),
            )
            if idx % 100 == 0 or idx == target:
                print(f"[vector_ingest] fundamentals fetched: {idx}/{target}")
                conn.commit()
        except Exception as exc:
            print(f"  [WARN] fundamentals {ticker}: {exc}")
    conn.commit(); conn.close()


def _fred_csv_fetch(series_id: str, start_date: dt.date, end_date: dt.date) -> pd.DataFrame:
    url = 'https://fred.stlouisfed.org/graph/fredgraph.csv'
    response = requests.get(url, params={'id': series_id, 'cosd': start_date.isoformat(), 'coed': end_date.isoformat()}, timeout=30, headers={'User-Agent': HTTP_USER_AGENT})
    response.raise_for_status()
    frame = pd.read_csv(io.StringIO(response.text))
    if frame.empty or 'DATE' not in frame.columns:
        return pd.DataFrame(columns=['date', 'value'])
    value_column = next((col for col in frame.columns if col != 'DATE'), None)
    if not value_column:
        return pd.DataFrame(columns=['date', 'value'])
    frame = frame.rename(columns={'DATE': 'date', value_column: 'value'})
    frame['date'] = pd.to_datetime(frame['date'], errors='coerce')
    frame['value'] = pd.to_numeric(frame['value'], errors='coerce')
    frame = frame.dropna(subset=['date', 'value'])
    return frame[['date', 'value']]


def ingest_fred_macro() -> None:
    conn = get_connection(); cur = conn.cursor()
    end_date = dt.date.today()
    start_date = end_date - dt.timedelta(days=5 * 365)
    provider = 'pandas_datareader'
    web = None
    try:
        import pandas_datareader.data as web  # type: ignore
    except ImportError:
        provider = 'fred_csv_fallback'
        print('[vector_ingest] pandas_datareader not installed. Using direct FRED CSV fallback.')

    for _, series_id in FRED_SERIES.items():
        try:
            if web is not None:
                series = web.DataReader(series_id, 'fred', start_date, end_date)
                values = series[series_id].dropna().items()
                rows = [(series_id, idx.date().isoformat(), float(val)) for idx, val in values]
            else:
                frame = _fred_csv_fetch(series_id, start_date, end_date)
                rows = [(series_id, row.date.date().isoformat(), float(row.value)) for row in frame.itertuples(index=False)]
            if rows:
                cur.executemany('INSERT OR REPLACE INTO macro_data (series_id, date, value) VALUES (?, ?, ?)', rows)
            print(f'[vector_ingest] FRED series loaded: {series_id} ({len(rows)} rows) via {provider}')
        except Exception as exc:
            print(f'  [WARN] FRED {series_id}: {exc}')
            log_activity(event_type='system', action='fred_series_failed', page_source='scheduler', entity_type='macro_series', entity_id=series_id, title='FRED series load failed', status='error', reason=str(exc), metadata={'provider': provider})
    conn.commit(); conn.close()


def prepare_universe() -> tuple[pd.DataFrame, list[str]]:
    init_db()
    universe_df = get_universe_df()
    tickers = universe_df['ticker'].dropna().astype(str).str.upper().tolist() if not universe_df.empty else []
    return universe_df, tickers


def run_market_refresh() -> list[str]:
    universe_df, tickers = prepare_universe()
    if not tickers:
        print('[vector_ingest] No tickers resolved. Aborting market refresh.')
        return []
    seed_stocks_master(universe_df)
    backfill_security_classification()
    priced_tickers = ingest_price_history(tickers)
    backfill_security_classification()
    return priced_tickers


def run_full() -> None:
    universe_df, tickers = prepare_universe()
    if not tickers:
        print('[vector_ingest] No tickers resolved. Aborting ingestion.')
        return
    seed_stocks_master(universe_df)
    backfill_security_classification()
    priced_tickers = ingest_price_history(tickers)
    metadata_targets = priced_tickers or tickers
    enrich_company_metadata(metadata_targets)
    backfill_security_classification()
    ingest_fundamentals(metadata_targets)
    ingest_fred_macro()
    print('[vector_ingest] Ingestion complete.')


def run() -> None:
    print('=' * 60)
    print('  OBSIDIAN VECTOR — Data Ingestion')
    print('=' * 60)
    run_full()


if __name__ == '__main__':
    run()
