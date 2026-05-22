from fastapi import APIRouter, Query
from api.db import get_connection
from api.logo_map import logo_url_for_ticker

router = APIRouter(prefix='/sectors', tags=['sectors'])

@router.get('')
def sector_summary():
    conn = get_connection()
    rows = conn.execute('''
        SELECT m.sector, COUNT(*) as stock_count, ROUND(AVG(s.opportunity_score),2) as avg_score,
               COUNT(DISTINCT COALESCE(m.country,'Unknown')) as countries, COUNT(DISTINCT COALESCE(m.region,'Unknown')) as regions
        FROM screening_scores s JOIN stocks_master m ON m.ticker=s.ticker
        WHERE s.score_date=(SELECT MAX(score_date) FROM screening_scores) AND COALESCE(m.sector,'Unknown') <> 'Unknown'
        GROUP BY m.sector ORDER BY avg_score DESC, stock_count DESC
    ''').fetchall()
    regional = conn.execute('''
        SELECT COALESCE(region,'Unknown') as region, COUNT(*) as stock_count, ROUND(AVG(s.opportunity_score),2) as avg_score
        FROM screening_scores s JOIN stocks_master m ON m.ticker=s.ticker
        WHERE s.score_date=(SELECT MAX(score_date) FROM screening_scores)
        GROUP BY COALESCE(region,'Unknown') ORDER BY avg_score DESC
    ''').fetchall()
    conn.close(); return {'sectors': [dict(r) for r in rows], 'regions': [dict(r) for r in regional]}

@router.get('/{sector_name}/stocks')
def sector_stocks(sector_name: str, limit: int = Query(default=50, ge=1, le=200)):
    conn = get_connection()
    rows = conn.execute('''
        SELECT s.ticker, m.company_name, m.country, m.region, m.development_class, m.asset_class, m.sector, m.exchange, m.website_url,
               s.opportunity_score, s.signal, s.valuation_score, s.growth_score, s.momentum_score,
               s.quality_score, s.policy_score, s.risk_score, p.close as current_price,
               f.price_base as forecast_base_30, f.current_price as forecast_current_30, f.confidence as forecast_confidence_30,
               f.forecast_status as forecast_status_30, f.status_reason as forecast_reason_30
        FROM screening_scores s JOIN stocks_master m ON m.ticker=s.ticker
        LEFT JOIN price_history p ON s.ticker = p.ticker AND p.date=(SELECT MAX(date) FROM price_history WHERE ticker=s.ticker)
        LEFT JOIN forecast_results f ON f.ticker=s.ticker AND f.forecast_date=(SELECT MAX(forecast_date) FROM forecast_results WHERE ticker=s.ticker) AND f.horizon_days=30
        WHERE s.score_date=(SELECT MAX(score_date) FROM screening_scores) AND COALESCE(m.sector,'Unknown') = ?
        ORDER BY s.opportunity_score DESC LIMIT ?
    ''', (sector_name, limit)).fetchall()
    conn.close()
    items=[]
    for r in rows:
        item=dict(r); item['logo_url']=logo_url_for_ticker(item.get('ticker'), item.get('website_url'), item.get('company_name')); items.append(item)
    return {'items': items}
