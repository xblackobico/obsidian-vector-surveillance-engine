from __future__ import annotations

from fastapi import APIRouter

from api.db import get_connection
from api.logo_map import logo_url_for_ticker
from configs.settings import FORECAST_REFRESH_HOURS, MACRO_REFRESH_HOURS, PRICE_REFRESH_MINUTES, SCHEDULE_INTERVAL_HOURS

router = APIRouter(prefix='/overview', tags=['overview'])

STRONG_BUY_SQL = '''
SELECT COUNT(*)
FROM screening_scores s
LEFT JOIN forecast_results f
  ON f.ticker = s.ticker
 AND f.forecast_date = (SELECT MAX(forecast_date) FROM forecast_results WHERE ticker=s.ticker)
 AND f.horizon_days = 30
WHERE s.score_date=?
  AND COALESCE(s.opportunity_score, 0) >= 60
  AND COALESCE(s.risk_score, 0) >= 40
  AND (
        (COALESCE(s.momentum_score, 0) >= 60 AND f.current_price IS NOT NULL AND f.price_base IS NOT NULL AND COALESCE(f.confidence, 0) >= 68 AND f.price_base >= f.current_price * 1.04)
        OR (COALESCE(s.quality_score, 0) >= 80 AND COALESCE(s.growth_score, 0) >= 75)
        OR (COALESCE(s.valuation_score, 0) >= 75 AND COALESCE(s.momentum_score, 0) >= 63)
      )
'''


@router.get('')
def get_overview():
    conn = get_connection(); cur = conn.cursor()
    latest_score_date = cur.execute('SELECT MAX(score_date) FROM screening_scores').fetchone()[0]
    latest_price_date = cur.execute('SELECT MAX(date) FROM price_history').fetchone()[0]
    latest_forecast_date = cur.execute('SELECT MAX(forecast_date) FROM forecast_results').fetchone()[0]
    latest_macro_date = cur.execute('SELECT MAX(date) FROM macro_data').fetchone()[0]
    tracked = cur.execute('SELECT COUNT(*) FROM stocks_master').fetchone()[0]
    priced_tickers = cur.execute('SELECT COUNT(DISTINCT ticker) FROM price_history').fetchone()[0]
    countries = cur.execute("SELECT COUNT(DISTINCT COALESCE(country,'Unknown')) FROM stocks_master").fetchone()[0]
    top = cur.execute('''
        SELECT s.ticker, m.company_name, m.country, m.sector, m.website_url,
               s.opportunity_score, s.signal, s.valuation_score, s.growth_score, s.momentum_score, s.quality_score, s.policy_score, s.risk_score,
               p.close as current_price,
               f.price_base as forecast_base_30, f.current_price as forecast_current_30, f.confidence as forecast_confidence_30,
               f.forecast_status as forecast_status_30, f.status_reason as forecast_reason_30
        FROM screening_scores s JOIN stocks_master m ON m.ticker=s.ticker
        LEFT JOIN price_history p ON p.ticker=s.ticker AND p.date=(SELECT MAX(date) FROM price_history WHERE ticker=s.ticker)
        LEFT JOIN forecast_results f ON f.ticker=s.ticker AND f.forecast_date=(SELECT MAX(forecast_date) FROM forecast_results WHERE ticker=s.ticker) AND f.horizon_days=30
        WHERE s.score_date=? ORDER BY s.opportunity_score DESC LIMIT 100
    ''', (latest_score_date,)).fetchall()
    strong_buys = cur.execute(STRONG_BUY_SQL, (latest_score_date,)).fetchone()[0]
    avg_score = cur.execute('SELECT ROUND(AVG(opportunity_score),2) FROM screening_scores WHERE score_date=?', (latest_score_date,)).fetchone()[0]
    regional = cur.execute('''
        SELECT COALESCE(region,'Unknown') as region, COUNT(*) as stock_count, ROUND(AVG(s.opportunity_score),2) as avg_score
        FROM screening_scores s JOIN stocks_master m ON m.ticker=s.ticker
        WHERE s.score_date=? GROUP BY COALESCE(region,'Unknown') ORDER BY avg_score DESC
    ''', (latest_score_date,)).fetchall()
    conn.close()
    top_items = []
    for r in top:
        item = dict(r)
        item['logo_url'] = logo_url_for_ticker(item.get('ticker'), item.get('website_url'), item.get('company_name'))
        top_items.append(item)
    coverage_pct = round((priced_tickers / tracked) * 100, 2) if tracked else 0.0
    return {
        'latest_score_date': latest_score_date,
        'latest_price_date': latest_price_date,
        'latest_forecast_date': latest_forecast_date,
        'latest_macro_date': latest_macro_date,
        'tracked_equities': tracked,
        'priced_tickers': priced_tickers,
        'price_coverage_pct': coverage_pct,
        'countries': countries,
        'strong_buys': strong_buys,
        'average_score': avg_score,
        'top_opportunities': top_items,
        'regional_opportunity': [dict(r) for r in regional],
        'refresh_plan': {
            'prices': f'every {PRICE_REFRESH_MINUTES} minutes',
            'scores': f'every {SCHEDULE_INTERVAL_HOURS} hours',
            'forecasts': f'every {FORECAST_REFRESH_HOURS} hours',
            'macro': f'every {MACRO_REFRESH_HOURS} hours',
        },
    }
