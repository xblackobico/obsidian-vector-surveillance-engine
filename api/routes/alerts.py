from datetime import datetime, timedelta
from fastapi import APIRouter, Query
from pydantic import BaseModel, EmailStr
from api.db import get_connection
from api.activity import log_activity

router = APIRouter(prefix='/alerts', tags=['alerts'])

class AlertRuleIn(BaseModel):
    ticker: str
    condition: str
    threshold: float
    email: EmailStr
    note: str | None = None

@router.get('')
def list_alerts(limit: int = Query(default=100, ge=1, le=500)):
    conn = get_connection()
    rules = conn.execute(
        '''
        SELECT r.*, m.company_name, m.country, m.sector
        FROM alert_rules r
        LEFT JOIN stocks_master m ON m.ticker=r.ticker
        ORDER BY r.created_at DESC
        LIMIT ?
        ''',
        (limit,),
    ).fetchall()
    triggered = conn.execute(
        '''
        SELECT a.*, m.company_name, m.country, m.sector
        FROM alerts_log a
        LEFT JOIN stocks_master m ON m.ticker=a.ticker
        ORDER BY triggered_at DESC
        LIMIT ?
        ''',
        (limit,),
    ).fetchall()
    conn.close()
    return {'rules': [dict(r) for r in rules], 'items': [dict(r) for r in triggered], 'count': len(triggered)}

@router.post('/rules')
def create_alert_rule(payload: AlertRuleIn):
    conn = get_connection()
    cursor = conn.execute(
        'INSERT INTO alert_rules (ticker, condition, threshold, email, note) VALUES (?, ?, ?, ?, ?)',
        (payload.ticker.upper(), payload.condition, payload.threshold, payload.email, payload.note),
    )
    rule_id = cursor.lastrowid
    conn.commit()
    conn.close()
    log_activity(event_type='alert', action='created', page_source='alerts', entity_type='alert_rule', entity_id=rule_id, ticker=payload.ticker, title='Alert rule created', new_value=payload.model_dump())
    return {'status': 'created'}

@router.put('/rules/{rule_id}')
def update_alert_rule(rule_id: int, payload: AlertRuleIn):
    conn = get_connection()
    old_row = conn.execute('SELECT * FROM alert_rules WHERE id=?', (rule_id,)).fetchone()
    conn.execute(
        'UPDATE alert_rules SET ticker=?, condition=?, threshold=?, email=?, note=? WHERE id=?',
        (payload.ticker.upper(), payload.condition, payload.threshold, payload.email, payload.note, rule_id),
    )
    conn.commit()
    conn.close()
    log_activity(event_type='alert', action='updated', page_source='alerts', entity_type='alert_rule', entity_id=rule_id, ticker=payload.ticker, title='Alert rule updated', old_value=dict(old_row) if old_row else None, new_value=payload.model_dump())
    return {'status': 'updated'}

@router.delete('/rules/{rule_id}')
def delete_alert_rule(rule_id: int):
    conn = get_connection()
    old_row = conn.execute('SELECT * FROM alert_rules WHERE id=?', (rule_id,)).fetchone()
    conn.execute('DELETE FROM alert_rules WHERE id=?', (rule_id,))
    conn.commit()
    conn.close()
    log_activity(event_type='alert', action='deleted', page_source='alerts', entity_type='alert_rule', entity_id=rule_id, ticker=(old_row['ticker'] if old_row else None), title='Alert rule deleted', old_value=dict(old_row) if old_row else None)
    return {'status': 'deleted'}

@router.get('/calendar')
def calendar_items():
    today = datetime.utcnow().date()
    events = [
        {
            'date': str(today),
            'title': 'FOMC Calendar and policy releases',
            'category': 'Macro',
            'source': 'Federal Reserve',
            'detail': 'Federal Reserve meeting schedule, statements, minutes and policy materials for rate-sensitive market monitoring.',
            'url': 'https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm',
        },
        {
            'date': str(today + timedelta(days=1)),
            'title': 'CPI inflation release schedule',
            'category': 'Inflation',
            'source': 'U.S. Bureau of Labor Statistics',
            'detail': 'Official CPI release schedule and inflation updates used to assess macro pressure on growth and technology names.',
            'url': 'https://www.bls.gov/schedule/news_release/cpi.htm',
        },
        {
            'date': str(today + timedelta(days=2)),
            'title': 'Employment situation and labor-market releases',
            'category': 'Macro',
            'source': 'U.S. Bureau of Labor Statistics',
            'detail': 'Payrolls, unemployment and labor data used to gauge rate-path pressure and macro sensitivity across sectors.',
            'url': 'https://www.bls.gov/schedule/news_release/empsit.htm',
        },
        {
            'date': str(today + timedelta(days=3)),
            'title': 'PCE and GDP release schedule',
            'category': 'Growth',
            'source': 'U.S. Bureau of Economic Analysis',
            'detail': 'Official BEA release calendar covering GDP, PCE inflation and other macro data relevant to policy and market trend analysis.',
            'url': 'https://www.bea.gov/news/schedule',
        },
        {
            'date': str(today + timedelta(days=4)),
            'title': 'FedWatch policy probability monitor',
            'category': 'Rates',
            'source': 'CME Group',
            'detail': 'Market-implied policy path expectations that help frame short-term rate-sensitive positioning and surveillance.',
            'url': 'https://www.cmegroup.com/markets/interest-rates/cme-fedwatch-tool.html',
        },
        {
            'date': str(today + timedelta(days=7)),
            'title': 'Weekly internal watchlist surveillance reset',
            'category': 'System',
            'source': 'Obsidian Vector',
            'detail': 'Refresh watchlists, alerts and research follow-ups after reviewing macro catalysts, technical breaks and portfolio priorities.',
            'url': None,
        },
    ]
    return {'items': events}
