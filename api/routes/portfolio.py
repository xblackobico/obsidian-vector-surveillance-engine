from collections import defaultdict
from datetime import datetime, timedelta
from math import isnan

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator

from api.db import get_connection
from api.logo_map import logo_url_for_ticker
from api.activity import log_activity

router = APIRouter(prefix='/portfolio', tags=['portfolio'])

class TradeIn(BaseModel):
    ticker: str
    side: str
    shares: float
    price: float
    fee: float = 0
    note: str | None = None

    @field_validator('ticker')
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        value = (value or '').strip().upper()
        if not value:
            raise ValueError('Ticker is required')
        return value

    @field_validator('side')
    @classmethod
    def normalize_side(cls, value: str) -> str:
        value = (value or '').strip().upper()
        if value not in {'BUY', 'SELL'}:
            raise ValueError('Side must be BUY or SELL')
        return value

    @field_validator('shares', 'price')
    @classmethod
    def positive_values(cls, value: float) -> float:
        if value is None or isnan(float(value)) or float(value) <= 0:
            raise ValueError('Shares and price must be positive numbers')
        return float(value)

    @field_validator('fee')
    @classmethod
    def fee_non_negative(cls, value: float) -> float:
        value = float(value or 0)
        if value < 0:
            raise ValueError('Fee cannot be negative')
        return value


def _action_signal(item: dict) -> tuple[str, str]:
    score = float(item.get('opportunity_score') or 0)
    pl_pct = float(item.get('unrealized_pl_pct') or 0)
    weight = float(item.get('portfolio_weight') or 0)
    risk = float(item.get('risk_score') or 50)
    momentum = float(item.get('momentum_score') or 50)
    forecast = item.get('forecast_upside_pct_30')
    forecast = float(forecast) if forecast is not None else None
    forecast_status = str(item.get('forecast_status') or '').lower()
    if weight >= 70:
        return 'RISK ALERT', 'Portfolio concentration is extremely high for this position.'
    if weight >= 40 and pl_pct > 15 and score < 60:
        return 'TRIM', 'Large portfolio weight with gains already extended beyond score support.'
    if pl_pct < -12 and (score < 50 or risk < 35):
        return 'DEFEND', 'Loss is deep and risk-adjusted support is weak.'
    if forecast_status == 'modeled' and forecast is not None and forecast >= 6 and score >= 60 and momentum >= 58:
        return 'ACCUMULATE', 'Score, momentum and 30-day modeled upside all support additional exposure.'
    if forecast is None and score >= 62 and momentum >= 60 and risk >= 45:
        return 'HOLD', 'Forecast unavailable, but core score and momentum remain constructive.'
    if score >= 57 and momentum >= 52 and risk >= 40:
        return 'HOLD', 'Signal quality remains acceptable, but not strong enough for higher conviction.'
    if score < 55:
        return 'REVIEW', 'Opportunity score has weakened and should be reviewed before the next cycle.'
    return 'MONITOR', 'Mixed evidence. Keep under observation.'


def _rebuild_portfolio_state(conn):
    trades = conn.execute('SELECT * FROM portfolio_transactions ORDER BY traded_at ASC, id ASC').fetchall()
    positions = {}
    realized = defaultdict(float)
    tx_rows = [dict(r) for r in trades]
    for tx in tx_rows:
        ticker, side = tx['ticker'], str(tx['side']).upper()
        shares, price, fee = float(tx['shares'] or 0), float(tx['price'] or 0), float(tx['fee'] or 0)
        pos = positions.get(ticker, {'shares': 0.0, 'average_cost': 0.0})
        if side == 'BUY':
            new_shares = pos['shares'] + shares
            total_cost = pos['shares'] * pos['average_cost'] + shares * price + fee
            positions[ticker] = {'shares': new_shares, 'average_cost': total_cost / new_shares if new_shares > 0 else 0.0}
        else:
            if shares > pos['shares'] + 1e-9:
                raise HTTPException(status_code=400, detail=f'SELL exceeds current holdings for {ticker}')
            realized[ticker] += (price - pos['average_cost']) * shares - fee
            new_shares = pos['shares'] - shares
            positions[ticker] = {'shares': new_shares, 'average_cost': pos['average_cost'] if new_shares > 0 else 0.0}
    conn.execute('DELETE FROM portfolio_positions')
    for ticker, pos in positions.items():
        if pos['shares'] > 0:
            conn.execute("INSERT INTO portfolio_positions (ticker, shares, average_cost, updated_at) VALUES (?, ?, ?, datetime('now'))", (ticker, round(pos['shares'], 8), round(pos['average_cost'], 8)))
    conn.commit()
    return tx_rows, realized


def _allocation_items(holdings, key):
    buckets = defaultdict(float)
    for item in holdings:
        buckets[item.get(key) or 'Unknown'] += float(item.get('market_value') or 0)
    return [{'label': label, 'value': round(value, 2)} for label, value in sorted(buckets.items(), key=lambda x: -x[1])]


def _validate_trade_payload(conn, payload: TradeIn, *, exclude_trade_id: int | None = None):
    ticker = payload.ticker
    exists = conn.execute('SELECT 1 FROM stocks_master WHERE ticker=?', (ticker,)).fetchone()
    if not exists:
        raise HTTPException(status_code=404, detail='Ticker not found in system universe')
    if payload.side == 'SELL':
        current_position = conn.execute('SELECT shares FROM portfolio_positions WHERE ticker=?', (ticker,)).fetchone()
        current_shares = float(current_position['shares']) if current_position else 0.0
        if exclude_trade_id is not None:
            # rebuild after excluding the current trade for accurate validation
            temp = conn.execute('SELECT * FROM portfolio_transactions WHERE id != ? ORDER BY traded_at ASC, id ASC', (exclude_trade_id,)).fetchall()
            positions = {}
            for tx in temp:
                t_ticker, side = tx['ticker'], str(tx['side']).upper()
                shares, price, fee = float(tx['shares'] or 0), float(tx['price'] or 0), float(tx['fee'] or 0)
                pos = positions.get(t_ticker, {'shares': 0.0, 'average_cost': 0.0})
                if side == 'BUY':
                    new_shares = pos['shares'] + shares
                    total_cost = pos['shares'] * pos['average_cost'] + shares * price + fee
                    positions[t_ticker] = {'shares': new_shares, 'average_cost': total_cost / new_shares if new_shares > 0 else 0.0}
                else:
                    new_shares = pos['shares'] - shares
                    positions[t_ticker] = {'shares': new_shares, 'average_cost': pos['average_cost'] if new_shares > 0 else 0.0}
            current_shares = positions.get(ticker, {}).get('shares', 0.0)
        if payload.shares > current_shares + 1e-9:
            raise HTTPException(status_code=400, detail=f'SELL exceeds current holdings for {ticker}')


def _duplicate_trade(conn, payload: TradeIn, *, exclude_trade_id: int | None = None):
    dup_window = (datetime.utcnow() - timedelta(minutes=2)).strftime('%Y-%m-%d %H:%M:%S')
    sql = '''SELECT id FROM portfolio_transactions WHERE ticker=? AND side=? AND ABS(shares - ?) < 0.000001 AND ABS(price - ?) < 0.000001 AND ABS(COALESCE(fee,0) - ?) < 0.000001 AND traded_at >= ?'''
    params = [payload.ticker, payload.side, payload.shares, payload.price, payload.fee, dup_window]
    if exclude_trade_id is not None:
        sql += ' AND id != ?'
        params.append(exclude_trade_id)
    sql += ' ORDER BY traded_at DESC LIMIT 1'
    return conn.execute(sql, params).fetchone()


@router.get('')
def get_portfolio():
    conn = get_connection(); tx_rows, realized_map = _rebuild_portfolio_state(conn)
    positions = conn.execute('SELECT * FROM portfolio_positions ORDER BY updated_at DESC, ticker').fetchall()
    holdings = []; total_value = 0.0; cost_basis = 0.0; total_realized = round(sum(realized_map.values()), 2)
    for pos in positions:
        ticker = pos['ticker']; shares = float(pos['shares'] or 0); avg_cost = float(pos['average_cost'] or 0)
        if shares <= 0: continue
        price = conn.execute('SELECT close FROM price_history WHERE ticker=? ORDER BY date DESC LIMIT 1', (ticker,)).fetchone()
        master = conn.execute('SELECT company_name, sector, country, website_url, market_cap, asset_class FROM stocks_master WHERE ticker=?', (ticker,)).fetchone()
        score = conn.execute('SELECT opportunity_score, signal, valuation_score, growth_score, momentum_score, quality_score, policy_score, risk_score FROM screening_scores WHERE ticker=? ORDER BY score_date DESC LIMIT 1', (ticker,)).fetchone()
        forecast = conn.execute('SELECT current_price, price_base, confidence, forecast_status, status_reason FROM forecast_results WHERE ticker=? AND horizon_days=30 ORDER BY forecast_date DESC LIMIT 1', (ticker,)).fetchone()
        current_price = float(price['close']) if price else 0.0
        market_value = shares * current_price; basis = shares * avg_cost; unrealized = market_value - basis; pl_pct = ((market_value / basis) - 1) * 100 if basis > 0 else 0.0
        forecast_upside = None; forecast_status = None; forecast_reason = None
        if forecast:
            forecast_status = forecast['forecast_status']; forecast_reason = forecast['status_reason']
            if forecast['current_price'] and forecast['price_base'] and float(forecast['current_price']) > 0:
                forecast_upside = ((float(forecast['price_base']) / float(forecast['current_price'])) - 1) * 100
        item = {'ticker': ticker, 'company_name': master['company_name'] if master else ticker, 'sector': master['sector'] if master else None, 'country': master['country'] if master else None, 'asset_class': master['asset_class'] if master else None, 'market_cap': master['market_cap'] if master else None, 'shares': shares, 'average_cost': avg_cost, 'current_price': current_price, 'market_value': market_value, 'unrealized_pl': unrealized, 'unrealized_pl_pct': pl_pct, 'realized_pl': round(realized_map.get(ticker, 0.0), 2), 'forecast_upside_pct_30': forecast_upside, 'forecast_status': forecast_status, 'forecast_reason': forecast_reason, 'logo_url': logo_url_for_ticker(ticker, master['website_url'] if master else None, master['company_name'] if master else ticker)}
        if score: item.update(dict(score))
        holdings.append(item); total_value += market_value; cost_basis += basis
    for item in holdings:
        item['portfolio_weight'] = round((item['market_value'] / total_value) * 100, 2) if total_value else 0.0
        item['action_signal'], item['action_reason'] = _action_signal(item)
    max_weight = max((h.get('portfolio_weight') or 0) for h in holdings) if holdings else 0.0
    priority_rank = {'RISK ALERT':0,'DEFEND':1,'TRIM':2,'REVIEW':3,'ACCUMULATE':4,'HOLD':5,'MONITOR':6}
    summary = {'total_value': round(total_value, 2), 'cost_basis': round(cost_basis, 2), 'unrealized_pl': round(total_value - cost_basis, 2), 'unrealized_pl_pct': round((((total_value / cost_basis) - 1) * 100) if cost_basis else 0.0, 2), 'realized_pl': total_realized, 'positions_count': len(holdings), 'diversification_score': max(0.0, round(100 - max_weight, 2)) if holdings else 0.0, 'concentration_warning': 'Single-position concentration risk is elevated.' if max_weight >= 70 else ('Portfolio is still concentrated.' if max_weight >= 40 else None), 'priority_queue': [{k: h.get(k) for k in ['ticker','company_name','action_signal','action_reason','opportunity_score','unrealized_pl','portfolio_weight','forecast_upside_pct_30','forecast_status']} for h in sorted(holdings, key=lambda x: (priority_rank.get(x.get('action_signal'), 99), -(x.get('portfolio_weight') or 0)))[:6]]}
    conn.close()
    return {'summary': summary, 'holdings': holdings, 'transactions': list(reversed(tx_rows[-200:])), 'allocation': {'sector': _allocation_items(holdings, 'sector'), 'country': _allocation_items(holdings, 'country'), 'asset_class': _allocation_items(holdings, 'asset_class')}}


@router.post('/trades')
def create_trade(payload: TradeIn):
    conn = get_connection()
    _validate_trade_payload(conn, payload)
    duplicate = _duplicate_trade(conn, payload)
    if duplicate:
        conn.close(); raise HTTPException(status_code=409, detail='Duplicate trade detected. Refresh the page before retrying.')
    cursor = conn.execute('INSERT INTO portfolio_transactions (ticker, side, shares, price, fee, note) VALUES (?, ?, ?, ?, ?, ?)', (payload.ticker, payload.side, payload.shares, payload.price, payload.fee, payload.note))
    trade_id = cursor.lastrowid
    _rebuild_portfolio_state(conn)
    conn.close()
    log_activity(event_type='portfolio', action='trade_created', page_source='portfolio', entity_type='portfolio_transaction', entity_id=trade_id, ticker=payload.ticker, title=f'{payload.side} trade recorded', new_value=payload.model_dump())
    return {'status': 'created'}


@router.put('/trades/{trade_id}')
def update_trade(trade_id: int, payload: TradeIn):
    conn = get_connection()
    old_row = conn.execute('SELECT * FROM portfolio_transactions WHERE id=?', (trade_id,)).fetchone()
    if not old_row:
        conn.close(); raise HTTPException(status_code=404, detail='Trade not found')
    _validate_trade_payload(conn, payload, exclude_trade_id=trade_id)
    duplicate = _duplicate_trade(conn, payload, exclude_trade_id=trade_id)
    if duplicate:
        conn.close(); raise HTTPException(status_code=409, detail='Duplicate trade detected. Refresh the page before retrying.')
    conn.execute('UPDATE portfolio_transactions SET ticker=?, side=?, shares=?, price=?, fee=?, note=?, updated_at=datetime(\'now\') WHERE id=?', (payload.ticker, payload.side, payload.shares, payload.price, payload.fee, payload.note, trade_id))
    _rebuild_portfolio_state(conn)
    conn.close()
    log_activity(event_type='portfolio', action='trade_updated', page_source='portfolio', entity_type='portfolio_transaction', entity_id=trade_id, ticker=payload.ticker, title='Portfolio trade updated', old_value=dict(old_row), new_value=payload.model_dump())
    return {'status': 'updated'}


@router.delete('/trades/{trade_id}')
def delete_trade(trade_id: int):
    conn = get_connection()
    old_row = conn.execute('SELECT * FROM portfolio_transactions WHERE id=?', (trade_id,)).fetchone()
    conn.execute('DELETE FROM portfolio_transactions WHERE id=?', (trade_id,))
    _rebuild_portfolio_state(conn)
    conn.close()
    log_activity(event_type='portfolio', action='trade_deleted', page_source='portfolio', entity_type='portfolio_transaction', entity_id=trade_id, ticker=(old_row['ticker'] if old_row else None), title='Portfolio trade deleted', old_value=dict(old_row) if old_row else None)
    return {'status': 'deleted'}
