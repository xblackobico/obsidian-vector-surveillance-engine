# ============================================================
# vector_universe.py — High-Coverage Global Universe Builder
# ============================================================
from __future__ import annotations

import json
import time
from io import StringIO
from pathlib import Path
from typing import Iterable

import pandas as pd
import requests

from configs.settings import (
    STATIC_WATCHLIST,
    GLOBAL_TECH_LEADERS,
    EMERGING_MARKET_TECH,
    DEVELOPED_MARKET_TECH,
    UNIVERSE_MODE,
    MAX_TICKERS,
    UNIVERSE_CACHE_TTL_HOURS,
    HTTP_USER_AGENT,
    RAW_DATA_DIR,
    EXTERNAL_DATA_DIR,
    BASE_DIR,
)

WIKI_SOURCES = {
    "sp500": "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
    "nasdaq100": "https://en.wikipedia.org/wiki/Nasdaq-100",
    "dow30": "https://en.wikipedia.org/wiki/Dow_Jones_Industrial_Average",
}

OFFICIAL_SOURCES = {
    "sec_company_tickers": "https://www.sec.gov/files/company_tickers.json",
    "nasdaq_listed": "https://www.nasdaqtrader.com/dynamic/symdir/nasdaqlisted.txt",
    "other_listed": "https://www.nasdaqtrader.com/dynamic/symdir/otherlisted.txt",
}

CACHE_DIR = Path(RAW_DATA_DIR) / "universe_cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
GLOBAL_SYMBOL_MASTER = Path(EXTERNAL_DATA_DIR) / "global_symbol_master.csv"
MAPPING_PATH = Path(BASE_DIR) / "configs" / "country_region_mapping.json"


def _load_mapping() -> dict:
    try:
        return json.loads(MAPPING_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {"countries": {}, "exchange_country_fallback": {}}


def _normalize_symbol(symbol: str) -> str:
    symbol = str(symbol).strip().upper()
    return symbol.replace(".", "-")


def _is_cache_fresh(path: Path) -> bool:
    if not path.exists():
        return False
    age_hours = (time.time() - path.stat().st_mtime) / 3600
    return age_hours <= UNIVERSE_CACHE_TTL_HOURS


def _http_get(url: str) -> str:
    headers = {"User-Agent": HTTP_USER_AGENT}
    resp = requests.get(url, headers=headers, timeout=60)
    resp.raise_for_status()
    return resp.text


def _load_cached_text(name: str, url: str) -> str:
    path = CACHE_DIR / name
    if _is_cache_fresh(path):
        return path.read_text(encoding="utf-8")
    text = _http_get(url)
    path.write_text(text, encoding="utf-8")
    return text


def _read_html_tables(url: str):
    html = _load_cached_text(url.split('/')[-1] + '.html', url)
    return pd.read_html(StringIO(html))


def _dedupe(symbols: Iterable[str]) -> list[str]:
    output: list[str] = []
    seen = set()
    for symbol in symbols:
        symbol = _normalize_symbol(symbol)
        if not symbol or symbol in seen:
            continue
        seen.add(symbol)
        output.append(symbol)
    return output


def _annotate_country_fields(df: pd.DataFrame) -> pd.DataFrame:
    mapping = _load_mapping()
    countries = mapping.get("countries", {})
    exchange_fallback = mapping.get("exchange_country_fallback", {})
    df = df.copy()
    if "country" not in df.columns:
        df["country"] = "Unknown"
    if "exchange" not in df.columns:
        df["exchange"] = "Unknown"

    suffix_country = {
        'HK': 'Hong Kong', 'KS': 'South Korea', 'KQ': 'South Korea', 'T': 'Japan', 'TW': 'Taiwan',
        'TWO': 'Taiwan', 'NS': 'India', 'BO': 'India', 'AX': 'Australia', 'L': 'United Kingdom',
        'TO': 'Canada', 'V': 'Canada', 'SW': 'Switzerland', 'AS': 'Netherlands', 'PA': 'France',
        'DE': 'Germany', 'F': 'Germany', 'SA': 'Brazil', 'MX': 'Mexico', 'JK': 'Indonesia'
    }

    def resolve_country(row):
        country = str(row.get("country") or "Unknown").strip()
        if country and country != "Unknown":
            return country
        exchange = str(row.get("exchange") or "Unknown").strip().upper()
        if exchange in exchange_fallback:
            return exchange_fallback.get(exchange, "Unknown")
        ticker = str(row.get("ticker") or "")
        if '.' in ticker:
            suffix = ticker.split('.')[-1].upper()
            return suffix_country.get(suffix, "Unknown")
        if '-' in ticker:
            suffix = ticker.split('-')[-1].upper()
            return suffix_country.get(suffix, "Unknown")
        return "Unknown"

    df["country"] = df.apply(resolve_country, axis=1)
    df["region"] = df["country"].map(lambda c: countries.get(c, {}).get("region", "Unknown"))
    df["development_class"] = df["country"].map(lambda c: countries.get(c, {}).get("development_class", "Unknown"))
    if "is_active" not in df.columns:
        df["is_active"] = 1
    return df


def load_sp500() -> pd.DataFrame:
    try:
        tables = _read_html_tables(WIKI_SOURCES["sp500"])
        df = tables[0]
        col = "Symbol" if "Symbol" in df.columns else df.columns[0]
        out = pd.DataFrame({
            "ticker": [_normalize_symbol(x) for x in df[col].dropna().tolist()],
            "company_name": df.get("Security", df.get("Company", df[col])).astype(str),
            "sector": df.get("GICS Sector", "Unknown"),
            "industry": df.get("GICS Sub-Industry", "Unknown"),
            "country": "United States",
            "exchange": "NMS",
            "source": "wikipedia_sp500",
        })
        return out
    except Exception:
        return pd.DataFrame(columns=["ticker"])


def load_nasdaq100() -> pd.DataFrame:
    try:
        tables = _read_html_tables(WIKI_SOURCES["nasdaq100"])
        for df in tables:
            cols = {str(c).lower(): c for c in df.columns}
            if "ticker" in cols or "symbol" in cols:
                tcol = cols.get("ticker") or cols.get("symbol")
                ncol = cols.get("company") or cols.get("name") or tcol
                out = pd.DataFrame({
                    "ticker": [_normalize_symbol(x) for x in df[tcol].dropna().tolist()],
                    "company_name": df[ncol].astype(str),
                    "country": "United States",
                    "exchange": "NMS",
                    "source": "wikipedia_nasdaq100",
                })
                return out
        return pd.DataFrame(columns=["ticker"])
    except Exception:
        return pd.DataFrame(columns=["ticker"])


def load_dow30() -> pd.DataFrame:
    try:
        tables = _read_html_tables(WIKI_SOURCES["dow30"])
        for df in tables:
            cols = {str(c).lower(): c for c in df.columns}
            if "symbol" in cols:
                out = pd.DataFrame({
                    "ticker": [_normalize_symbol(x) for x in df[cols["symbol"]].dropna().tolist()],
                    "company_name": df.get(cols.get("company", cols["symbol"]), df[cols["symbol"]]).astype(str),
                    "country": "United States",
                    "exchange": "NYQ",
                    "source": "wikipedia_dow30",
                })
                return out
        return pd.DataFrame(columns=["ticker"])
    except Exception:
        return pd.DataFrame(columns=["ticker"])


def load_nasdaq_trader_symbols() -> pd.DataFrame:
    frames = []
    try:
        nasdaq_text = _load_cached_text('nasdaqlisted.txt', OFFICIAL_SOURCES['nasdaq_listed'])
        df = pd.read_csv(StringIO(nasdaq_text), sep='|')
        if 'Symbol' in df.columns:
            frames.append(pd.DataFrame({
                'ticker': df['Symbol'].dropna().map(_normalize_symbol),
                'company_name': df.get('Security Name', df['Symbol']).astype(str),
                'exchange': 'NMS',
                'country': 'United States',
                'source': 'nasdaqtrader_nasdaq'
            }))
    except Exception:
        pass
    try:
        other_text = _load_cached_text('otherlisted.txt', OFFICIAL_SOURCES['other_listed'])
        df = pd.read_csv(StringIO(other_text), sep='|')
        symbol_col = 'ACT Symbol' if 'ACT Symbol' in df.columns else 'NASDAQ Symbol' if 'NASDAQ Symbol' in df.columns else None
        if symbol_col:
            frames.append(pd.DataFrame({
                'ticker': df[symbol_col].dropna().map(_normalize_symbol),
                'company_name': df.get('Security Name', df[symbol_col]).astype(str),
                'exchange': df.get('Exchange', 'Unknown'),
                'country': 'United States',
                'source': 'nasdaqtrader_other'
            }))
    except Exception:
        pass
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=['ticker'])


def load_sec_company_tickers() -> pd.DataFrame:
    try:
        text = _load_cached_text('sec_company_tickers.json', OFFICIAL_SOURCES['sec_company_tickers'])
        payload = json.loads(text)
        values = payload.values() if isinstance(payload, dict) else payload
        rows = []
        for row in values:
            if isinstance(row, dict) and row.get('ticker'):
                rows.append({
                    'ticker': _normalize_symbol(row.get('ticker')),
                    'company_name': row.get('title') or row.get('name') or row.get('ticker'),
                    'exchange': 'Unknown',
                    'country': 'United States',
                    'source': 'sec_company_tickers'
                })
        return pd.DataFrame(rows)
    except Exception:
        return pd.DataFrame(columns=['ticker'])


def curated_global_frames() -> pd.DataFrame:
    rows = []
    for ticker in STATIC_WATCHLIST:
        rows.append({'ticker': _normalize_symbol(ticker), 'company_name': ticker, 'source': 'watchlist'})
    for ticker in GLOBAL_TECH_LEADERS:
        rows.append({'ticker': _normalize_symbol(ticker), 'company_name': ticker, 'source': 'global_tech_leaders'})
    for ticker in EMERGING_MARKET_TECH:
        rows.append({'ticker': _normalize_symbol(ticker), 'company_name': ticker, 'source': 'emerging_market_tech'})
    for ticker in DEVELOPED_MARKET_TECH:
        rows.append({'ticker': _normalize_symbol(ticker), 'company_name': ticker, 'source': 'developed_market_tech'})
    df = pd.DataFrame(rows)
    df['country'] = 'Unknown'
    df['exchange'] = 'Unknown'
    return df


def build_universe_dataframe(mode: str | None = None, max_tickers: int | None = None) -> pd.DataFrame:
    mode = (mode or UNIVERSE_MODE).lower()
    max_tickers = max_tickers or MAX_TICKERS

    sp500 = load_sp500()
    nasdaq100 = load_nasdaq100()
    dow30 = load_dow30()
    nasdaq_trader = load_nasdaq_trader_symbols()
    sec_tickers = load_sec_company_tickers()
    curated = curated_global_frames()

    if mode == 'watchlist':
        frames = [curated[curated['source'] == 'watchlist']]
    elif mode == 'us_large_cap':
        frames = [sp500, nasdaq100, dow30, curated[curated['source'] == 'watchlist']]
    elif mode == 'expanded_us':
        frames = [sp500, nasdaq100, dow30, nasdaq_trader, curated[curated['source'] == 'watchlist']]
    elif mode == 'us_all':
        frames = [sp500, nasdaq100, dow30, nasdaq_trader, sec_tickers, curated[curated['source'] == 'watchlist']]
    elif mode == 'global_ai':
        frames = [curated[curated['source'].isin(['watchlist', 'global_tech_leaders', 'developed_market_tech'])]]
    elif mode == 'global_developed':
        frames = [sp500, nasdaq100, dow30, curated[curated['source'].isin(['watchlist', 'developed_market_tech', 'global_tech_leaders'])], nasdaq_trader]
    elif mode == 'global_emerging':
        frames = [curated[curated['source'].isin(['emerging_market_tech', 'global_tech_leaders'])]]
    elif mode == 'global_max':
        frames = [sec_tickers, nasdaq_trader, sp500, nasdaq100, dow30, curated]
    else:
        frames = [curated[curated['source'] == 'watchlist']]

    df = pd.concat([f for f in frames if f is not None and not f.empty], ignore_index=True)
    if df.empty:
        return pd.DataFrame(columns=['ticker','company_name','country','region','development_class','exchange','sector','industry','source','is_active'])

    df['ticker'] = df['ticker'].map(_normalize_symbol)
    df = df[df['ticker'].astype(bool)].copy()
    df = _annotate_country_fields(df)
    for col in ['company_name','sector','industry','exchange','source']:
        if col not in df.columns:
            df[col] = 'Unknown'
    df = df.sort_values(['ticker','source']).drop_duplicates(subset=['ticker'], keep='first')
    if max_tickers:
        df = df.head(max_tickers)
    df.to_csv(GLOBAL_SYMBOL_MASTER, index=False)
    manifest = CACHE_DIR / f'universe_manifest_{mode}.csv'
    df.to_csv(manifest, index=False)
    return df


def build_universe(mode: str | None = None, max_tickers: int | None = None) -> list[str]:
    return build_universe_dataframe(mode=mode, max_tickers=max_tickers)['ticker'].tolist()

# Backward-compatible alias for older pipeline callers
def get_universe_df(mode: str | None = None, max_tickers: int | None = None) -> pd.DataFrame:
    return build_universe_dataframe(mode=mode, max_tickers=max_tickers)
