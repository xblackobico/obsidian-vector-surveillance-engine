from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from api.activity import log_activity
from api.db import get_connection
from api.logo_map import logo_url_for_ticker

router = APIRouter(prefix='/stocks', tags=['stocks'])

STANDARD_ASSET_CLASSES = ['Common Stock', 'ETF', 'ADR', 'REIT', 'Preferred Stock', 'Mutual Fund', 'Closed-End Fund', 'Trust / ETN', 'Index Product']


class WatchlistIn(BaseModel):
    ticker: str


def enrich_rows(rows):
    items = []
    for r in rows:
        item = dict(r)
        item['logo_url'] = logo_url_for_ticker(item.get('ticker'), item.get('website_url'), item.get('company_name'))
        items.append(item)
    return items


def summarize_forecast_rows(rows):
    out = {'status': 'unavailable', 'reason': 'No forecast rows available yet', 'as_of': None, 'items': []}
    if not rows:
        return out
    items = [dict(r) for r in rows]
    out['items'] = items
    out['as_of'] = items[0].get('forecast_date')
    thirty = next((r for r in items if int(r.get('horizon_days') or 0) == 30), items[0])
    out['status'] = thirty.get('forecast_status') or 'modeled'
    out['reason'] = thirty.get('status_reason')
    for item in items:
        horizon = int(item.get('horizon_days') or 0)
        if horizon:
            out[f'{horizon}d_base'] = item.get('price_base')
            out[f'{horizon}d_bull'] = item.get('price_bull')
            out[f'{horizon}d_bear'] = item.get('price_bear')
            out[f'{horizon}d_confidence'] = item.get('confidence')
    return out


@router.get('')
def list_stocks(search: str | None = None, country: str | None = None, region: str | None = None, development_class: str | None = None, sector: str | None = None, exchange: str | None = None, min_score: float = Query(default=0, ge=0, le=100), limit: int = Query(default=500, ge=1, le=5000)):
    conn = get_connection()
    sql = '''
        SELECT s.ticker, m.company_name, m.country, m.region, m.development_class,
               COALESCE(m.asset_class, 'Common Stock') as asset_class,
               m.sector, m.exchange, m.website_url,
               s.opportunity_score, s.signal, s.valuation_score, s.growth_score, s.momentum_score,
               s.quality_score, s.policy_score, s.risk_score,
               p.close as current_price,
               f.price_base as forecast_base_30, f.current_price as forecast_current_30, f.confidence as forecast_confidence_30,
               f.forecast_status as forecast_status_30, f.status_reason as forecast_reason_30,
               CASE WHEN w.ticker IS NULL THEN 0 ELSE 1 END as in_watchlist
        FROM screening_scores s
        JOIN stocks_master m ON m.ticker=s.ticker
        LEFT JOIN price_history p ON p.ticker=s.ticker AND p.date=(SELECT MAX(date) FROM price_history WHERE ticker=s.ticker)
        LEFT JOIN forecast_results f ON f.ticker=s.ticker AND f.forecast_date=(SELECT MAX(forecast_date) FROM forecast_results WHERE ticker=s.ticker) AND f.horizon_days=30
        LEFT JOIN watchlist_items w ON w.ticker=s.ticker
        WHERE s.score_date=(SELECT MAX(score_date) FROM screening_scores)
          AND s.opportunity_score >= ?
    '''
    params = [min_score]
    if search:
        q = f'%{search.lower()}%'
        sql += ' AND (LOWER(s.ticker) LIKE ? OR LOWER(COALESCE(m.company_name,"")) LIKE ? )'
        params.extend([q, q])
    if country:
        sql += ' AND m.country = ?'; params.append(country)
    if region:
        sql += ' AND m.region = ?'; params.append(region)
    if development_class:
        sql += " AND (m.development_class = ? OR COALESCE(m.asset_class, 'Common Stock') = ?)"
        params.extend([development_class, development_class])
    if sector:
        sql += ' AND m.sector = ?'; params.append(sector)
    if exchange:
        sql += ' AND m.exchange = ?'; params.append(exchange)
    sql += ' ORDER BY s.opportunity_score DESC LIMIT ?'; params.append(limit)
    rows = conn.execute(sql, params).fetchall(); conn.close()
    items = enrich_rows(rows)
    return {'items': items, 'count': len(items)}


@router.get('/filters')
def get_filters():
    conn = get_connection(); cur = conn.cursor()

    def vals(col):
        if col == 'asset_class':
            expr = "COALESCE(asset_class, 'Common Stock')"
            where_expr = expr
        else:
            expr = col
            where_expr = col
        return [r[0] for r in cur.execute(f"SELECT DISTINCT {expr} FROM stocks_master WHERE {where_expr} IS NOT NULL AND {where_expr} != '' ORDER BY {expr}").fetchall()]

    asset_classes = sorted({*vals('asset_class'), *STANDARD_ASSET_CLASSES})
    class_values = sorted({*vals('development_class'), *asset_classes})
    payload = {
        'countries': vals('country'),
        'regions': vals('region'),
        'development_classes': class_values,
        'asset_classes': asset_classes,
        'sectors': vals('sector'),
        'exchanges': vals('exchange'),
    }
    conn.close(); return payload


@router.get('/watchlist')
def watchlist_items():
    conn = get_connection()
    rows = conn.execute('''
        SELECT w.added_at, s.ticker, m.company_name, m.country, m.region, m.development_class,
               COALESCE(m.asset_class, 'Common Stock') as asset_class,
               m.sector, m.exchange, m.website_url, m.market_cap,
               s.opportunity_score, s.signal, s.valuation_score, s.growth_score, s.momentum_score,
               s.quality_score, s.policy_score, s.risk_score, p.close as current_price,
               f.price_base as forecast_base_30, f.current_price as forecast_current_30, f.confidence as forecast_confidence_30,
               f.forecast_status as forecast_status_30, f.status_reason as forecast_reason_30
        FROM watchlist_items w
        JOIN screening_scores s ON s.ticker=w.ticker AND s.score_date=(SELECT MAX(score_date) FROM screening_scores)
        JOIN stocks_master m ON m.ticker=w.ticker
        LEFT JOIN price_history p ON p.ticker=w.ticker AND p.date=(SELECT MAX(date) FROM price_history WHERE ticker=w.ticker)
        LEFT JOIN forecast_results f ON f.ticker=w.ticker AND f.forecast_date=(SELECT MAX(forecast_date) FROM forecast_results WHERE ticker=w.ticker) AND f.horizon_days=30
        ORDER BY w.added_at DESC
    ''').fetchall()
    conn.close(); return {'items': enrich_rows(rows)}


@router.post('/watchlist')
def add_watchlist(payload: WatchlistIn):
    conn = get_connection()
    ticker = payload.ticker.upper()
    conn.execute('INSERT OR IGNORE INTO watchlist_items (ticker) VALUES (?)', (ticker,))
    conn.commit()
    conn.close()
    log_activity(event_type='watchlist', action='added', page_source='watchlist', entity_type='watchlist_item', entity_id=ticker, ticker=ticker, title='Watchlist add', new_value={'ticker': ticker})
    return {'status': 'added'}


@router.delete('/watchlist/{ticker}')
def remove_watchlist(ticker: str):
    ticker = ticker.upper()
    conn = get_connection()
    conn.execute('DELETE FROM watchlist_items WHERE ticker=?', (ticker,))
    conn.commit()
    conn.close()
    log_activity(event_type='watchlist', action='removed', page_source='watchlist', entity_type='watchlist_item', entity_id=ticker, ticker=ticker, title='Watchlist remove', old_value={'ticker': ticker})
    return {'status': 'removed'}


@router.get('/review/{ticker}')
def review_item(ticker: str):
    conn = get_connection()
    master = conn.execute('SELECT * FROM stocks_master WHERE ticker=?', (ticker.upper(),)).fetchone()
    score = conn.execute('SELECT * FROM screening_scores WHERE ticker=? ORDER BY score_date DESC LIMIT 1', (ticker.upper(),)).fetchone()
    current_price_row = conn.execute('SELECT close FROM price_history WHERE ticker=? ORDER BY date DESC LIMIT 1', (ticker.upper(),)).fetchone()
    if not master:
        conn.close(); raise HTTPException(status_code=404, detail='Ticker not found')
    m = dict(master); s = dict(score) if score else {}; company = m.get('company_name') or ticker.upper(); wiki = 'https://en.wikipedia.org/wiki/' + company.replace(' ', '_')
    payload = {'ticker': ticker.upper(), 'company_name': company, 'logo_url': logo_url_for_ticker(ticker, m.get('website_url'), company), 'links': {'company_profile': f'https://finance.yahoo.com/quote/{ticker.upper()}/profile','wikipedia': wiki,'news': f'https://finance.yahoo.com/quote/{ticker.upper()}/news','statistics': f'https://finance.yahoo.com/quote/{ticker.upper()}/key-statistics'}, 'summary': {'country': m.get('country'), 'region': m.get('region'), 'sector': m.get('sector'), 'exchange': m.get('exchange'), 'market_cap': m.get('market_cap'), 'asset_class': m.get('asset_class') or 'Common Stock', 'current_price': current_price_row[0] if current_price_row else None, 'opportunity_score': s.get('opportunity_score'), 'signal': s.get('signal'), 'valuation_score': s.get('valuation_score'), 'growth_score': s.get('growth_score'), 'momentum_score': s.get('momentum_score'), 'quality_score': s.get('quality_score'), 'policy_score': s.get('policy_score'), 'risk_score': s.get('risk_score')}}
    conn.close(); return payload


@router.get('/{ticker}')
def get_stock_detail(ticker: str):
    conn = get_connection(); cur = conn.cursor(); master = cur.execute('SELECT * FROM stocks_master WHERE ticker=?', (ticker.upper(),)).fetchone()
    if not master:
        conn.close(); return {'error': 'Ticker not found'}
    score = cur.execute('SELECT * FROM screening_scores WHERE ticker=? ORDER BY score_date DESC LIMIT 1', (ticker.upper(),)).fetchone()
    forecast_rows = cur.execute('SELECT * FROM forecast_results WHERE ticker=? ORDER BY forecast_date DESC, horizon_days ASC LIMIT 6', (ticker.upper(),)).fetchall()
    tech = cur.execute('SELECT * FROM technical_indicators WHERE ticker=? ORDER BY date DESC LIMIT 1', (ticker.upper(),)).fetchone()
    prices = cur.execute('SELECT date, open, high, low, close, volume FROM price_history WHERE ticker=? ORDER BY date DESC LIMIT 1500', (ticker.upper(),)).fetchall()
    alerts = cur.execute('SELECT * FROM alerts_log WHERE ticker=? ORDER BY triggered_at DESC LIMIT 10', (ticker.upper(),)).fetchall()
    notes = cur.execute('SELECT * FROM research_notes WHERE ticker=? ORDER BY note_date DESC LIMIT 50', (ticker.upper(),)).fetchall()
    master_dict = dict(master); master_dict['asset_class'] = master_dict.get('asset_class') or 'Common Stock'; conn.close()
    return {'profile': {**master_dict, 'logo_url': logo_url_for_ticker(ticker, master_dict.get('website_url'), master_dict.get('company_name'))}, 'score': dict(score) if score else None, 'technical': dict(tech) if tech else None, 'forecast': [dict(r) for r in forecast_rows], 'forecast_summary': summarize_forecast_rows(forecast_rows), 'prices': [dict(r) for r in reversed(prices)], 'alerts': [dict(r) for r in alerts], 'notes': [dict(r) for r in notes]}
