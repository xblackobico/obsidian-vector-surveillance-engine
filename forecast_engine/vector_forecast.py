# ============================================================
# vector_forecast.py — Forecast Engine
# ============================================================
import sys, os
import pandas as pd, numpy as np
from sklearn.ensemble import RandomForestRegressor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from configs.settings import FORECAST_HORIZONS
from database.vector_database import get_connection

FEATURES = ['close','rsi_14','macd_hist','sma_50','sma_200','atr_14','volume_sma_20','pe_ratio','revenue_growth','operating_margin']


def prepare_features(ticker: str, conn) -> pd.DataFrame:
    df = pd.read_sql("""
        SELECT p.date, p.close, p.volume, t.rsi_14, t.macd_hist, t.sma_50, t.sma_200, t.atr_14, t.volume_sma_20
        FROM price_history p JOIN technical_indicators t ON p.ticker=t.ticker AND p.date=t.date
        WHERE p.ticker=? ORDER BY p.date
    """, conn, params=(ticker,))
    if df.empty:
        return pd.DataFrame()
    df['date'] = pd.to_datetime(df['date'])
    df.set_index('date', inplace=True)
    fdf = pd.read_sql("SELECT fetch_date as date, pe_ratio, revenue_growth, operating_margin FROM fundamentals WHERE ticker=? ORDER BY fetch_date", conn, params=(ticker,))
    if not fdf.empty:
        fdf['date'] = pd.to_datetime(fdf['date'])
        fdf.set_index('date', inplace=True)
        df = pd.merge_asof(df.sort_index(), fdf.sort_index(), left_index=True, right_index=True, direction='nearest')
    else:
        df['pe_ratio']=0.0; df['revenue_growth']=0.0; df['operating_margin']=0.0
    return sanitize_feature_frame(df)


def sanitize_feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty: return df
    out = df.copy()
    numeric_cols = out.select_dtypes(include=[np.number]).columns
    out[numeric_cols] = out[numeric_cols].replace([np.inf, -np.inf], np.nan)
    for col in numeric_cols:
        s = pd.to_numeric(out[col], errors='coerce').clip(-1e12, 1e12)
        if s.notna().sum() > 5:
            lo, hi = s.quantile(0.01), s.quantile(0.99)
            s = s.clip(lo if pd.notna(lo) else -1e12, hi if pd.notna(hi) else 1e12)
        out[col] = s
    out = out.bfill().ffill().dropna(subset=['close'])
    return out


def fallback_forecast(df: pd.DataFrame, horizon: int, current_price: float, reason: str) -> dict:
    closes = df['close'].dropna().astype(float)
    recent_returns = closes.pct_change().replace([np.inf, -np.inf], np.nan).dropna().tail(60)
    drift = float(np.clip(recent_returns.median() if not recent_returns.empty else 0.0, -0.02, 0.02))
    vol = float(np.clip(recent_returns.std() if not recent_returns.empty else 0.02, 0.01, 0.12))
    projected_return = drift * horizon
    base = float(np.clip(current_price * (1 + projected_return), current_price * 0.55, current_price * 1.7))
    band = current_price * vol * np.sqrt(max(horizon, 1)) * 1.1
    bull = float(np.clip(base + band, current_price * 0.6, current_price * 2.1))
    bear = float(np.clip(base - band, current_price * 0.25, current_price * 1.5))
    confidence = float(np.clip(55 + len(closes) / 10 - vol * 100, 32, 72))
    return {'price_base': round(base,2), 'price_bull': round(max(base,bull),2), 'price_bear': round(min(base,bear),2), 'current_price': round(current_price,2), 'confidence': round(confidence,1), 'forecast_status':'fallback', 'status_reason':reason, 'model_name':'trend_atr_fallback', 'source_mode':'fallback'}


def insert_forecast(cur, ticker, forecast_date, horizon, payload):
    cur.execute("""
        INSERT INTO forecast_results (ticker, forecast_date, horizon_days, price_base, price_bull, price_bear, current_price, confidence, forecast_status, status_reason, model_name, source_mode, modeled_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,datetime('now'))
        ON CONFLICT(ticker, forecast_date, horizon_days) DO UPDATE SET
            price_base=excluded.price_base, price_bull=excluded.price_bull, price_bear=excluded.price_bear,
            current_price=excluded.current_price, confidence=excluded.confidence, forecast_status=excluded.forecast_status,
            status_reason=excluded.status_reason, model_name=excluded.model_name, source_mode=excluded.source_mode, modeled_at=datetime('now')
    """, (ticker, forecast_date, horizon, payload.get('price_base'), payload.get('price_bull'), payload.get('price_bear'), payload.get('current_price'), payload.get('confidence'), payload.get('forecast_status'), payload.get('status_reason'), payload.get('model_name'), payload.get('source_mode')))


def model_horizon(df: pd.DataFrame, horizon: int, current_price: float) -> dict:
    work = df.copy(); work[f'target_{horizon}'] = work['close'].shift(-horizon)
    train_df = work.dropna(subset=[f'target_{horizon}']).copy()
    if len(train_df) < 55:
        return fallback_forecast(df, horizon, current_price, f'insufficient_model_rows:{len(train_df)}')
    available = [f for f in FEATURES if f in train_df.columns]
    X = train_df[available].apply(pd.to_numeric, errors='coerce').replace([np.inf,-np.inf], np.nan).bfill().ffill().dropna().clip(-1e9,1e9)
    if len(X) < 55:
        return fallback_forecast(df, horizon, current_price, 'invalid_feature_matrix')
    y = pd.to_numeric(train_df.loc[X.index, f'target_{horizon}'], errors='coerce')
    valid = y.notna() & np.isfinite(y)
    X, y = X.loc[valid], y.loc[valid]
    if len(X) < 55:
        return fallback_forecast(df, horizon, current_price, 'insufficient_valid_targets')
    latest = pd.DataFrame([df[available].iloc[-1]]).apply(pd.to_numeric, errors='coerce').replace([np.inf,-np.inf], np.nan).bfill().ffill().fillna(0).clip(-1e9,1e9)
    model = RandomForestRegressor(n_estimators=120, max_depth=6, min_samples_leaf=3, random_state=42, n_jobs=-1)
    model.fit(X, y)
    base_pred = float(model.predict(latest)[0])
    ret = df['close'].pct_change().replace([np.inf,-np.inf], np.nan).dropna().tail(90)
    daily_vol = float(np.clip(ret.std() if not ret.empty else 0.02, 0.01, 0.12))
    band = current_price * daily_vol * np.sqrt(max(horizon,1)) * 1.35
    base_pred = float(np.clip(base_pred, current_price * 0.5, current_price * 1.9))
    bull_pred = float(np.clip(base_pred + band, current_price * 0.55, current_price * 2.15))
    bear_pred = float(np.clip(base_pred - band, current_price * 0.2, current_price * 1.6))
    score = model.score(X, y)
    conf = float(np.clip((score if np.isfinite(score) else 0.0) * 100, 30, 95))
    return {'price_base': round(base_pred,2), 'price_bull': round(max(base_pred,bull_pred),2), 'price_bear': round(min(base_pred,bear_pred),2), 'current_price': round(current_price,2), 'confidence': round(conf,1), 'forecast_status':'modeled', 'status_reason':None, 'model_name':'random_forest_regressor', 'source_mode':'ml'}


def generate_forecasts() -> int:
    conn = get_connection(); c = conn.cursor()
    tickers = pd.read_sql("SELECT ticker FROM stocks_master WHERE COALESCE(is_active,1)=1", conn)['ticker'].tolist()
    today = pd.Timestamp.now().strftime('%Y-%m-%d')
    c.execute('DELETE FROM forecast_results WHERE forecast_date=?', (today,))
    total = modeled = fallback = skipped = 0
    print(f"[vector_forecast] Generating forecasts for {len(tickers)} tickers over {FORECAST_HORIZONS} days...")
    for ticker in tickers:
        try:
            df = prepare_features(ticker, conn)
            if df.empty or len(df) < 20:
                price_row = c.execute('SELECT close FROM price_history WHERE ticker=? ORDER BY date DESC LIMIT 1', (ticker,)).fetchone()
                current = float(price_row[0]) if price_row else None
                for h in FORECAST_HORIZONS:
                    insert_forecast(c, ticker, today, h, {'price_base':None,'price_bull':None,'price_bear':None,'current_price':current,'confidence':None,'forecast_status':'skipped_insufficient_data','status_reason':f'usable_rows:{len(df)}','model_name':None,'source_mode':'skip'})
                    total += 1
                skipped += 1
                continue
            current = float(df['close'].iloc[-1])
            for h in FORECAST_HORIZONS:
                payload = model_horizon(df, h, current)
                insert_forecast(c, ticker, today, h, payload)
                total += 1
                if payload['forecast_status'] == 'modeled': modeled += 1
                elif payload['forecast_status'] == 'fallback': fallback += 1
        except Exception as exc:
            price_row = c.execute('SELECT close FROM price_history WHERE ticker=? ORDER BY date DESC LIMIT 1', (ticker,)).fetchone()
            current = float(price_row[0]) if price_row else None
            for h in FORECAST_HORIZONS:
                insert_forecast(c, ticker, today, h, {'price_base':None,'price_bull':None,'price_bear':None,'current_price':current,'confidence':None,'forecast_status':'error','status_reason':str(exc)[:240],'model_name':None,'source_mode':'error'})
                total += 1
            skipped += 1
        conn.commit()
    conn.close()
    print(f"[vector_forecast] horizon_records={total} | modeled={modeled} | fallback={fallback} | skipped={skipped}")
    return total


def run() -> None:
    print('=' * 60)
    print('  OBSIDIAN VECTOR — Forecast Engine')
    print('=' * 60)
    total = generate_forecasts()
    print(f"\n[vector_forecast] Complete. {total} total horizon records generated.")

if __name__ == '__main__':
    run()
