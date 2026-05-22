# ============================================================
# vector_alerts.py — Alert Engine
# PROJECT OBSIDIAN VECTOR — SURVEILLANCE ENGINE
# ============================================================

import sys
import os
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from configs.settings import (
    ALERT_SCORE_SPIKE, ALERT_PRICE_MOVE_PCT,
    ALERT_RSI_OVERSOLD, ALERT_RSI_OVERBOUGHT
)
from database.vector_database import get_connection

def generate_alerts() -> int:
    conn = get_connection()
    c = conn.cursor()
    today = pd.Timestamp.now().strftime("%Y-%m-%d")
    alerts_fired = 0
    
    # 1. Price Move Alerts
    price_df = pd.read_sql(f"""
        SELECT ticker, close, open 
        FROM price_history WHERE date = '{today}'
    """, conn)
    
    for _, row in price_df.iterrows():
        if not row["open"]: continue
        change_pct = ((row["close"] - row["open"]) / row["open"]) * 100
        if abs(change_pct) >= ALERT_PRICE_MOVE_PCT:
            severity = "HIGH" if abs(change_pct) >= 10 else "MEDIUM"
            msg = f"Significant price move: {change_pct:+.1f}% today"
            c.execute("""
                INSERT INTO alerts_log (ticker, alert_type, severity, message, value, threshold)
                VALUES (?,?,?,?,?,?)
            """, (row["ticker"], "PRICE_MOVE", severity, msg, round(change_pct, 1), ALERT_PRICE_MOVE_PCT))
            alerts_fired += 1
            print(f"  [ALERT] {row['ticker']}: {msg}")

    # 2. Opportunity Score Spike Alerts
    score_df = pd.read_sql(f"""
        SELECT ticker, opportunity_score, signal 
        FROM screening_scores WHERE score_date = '{today}'
    """, conn)
    
    for _, row in score_df.iterrows():
        if row["opportunity_score"] >= ALERT_SCORE_SPIKE:
            severity = "HIGH" if row["opportunity_score"] >= 85 else "MEDIUM"
            msg = f"High Opportunity Score: {row['opportunity_score']:.1f} ({row['signal']})"
            c.execute("""
                INSERT INTO alerts_log (ticker, alert_type, severity, message, value, threshold)
                VALUES (?,?,?,?,?,?)
            """, (row["ticker"], "SCORE_SPIKE", severity, msg, round(row["opportunity_score"], 1), ALERT_SCORE_SPIKE))
            alerts_fired += 1
            print(f"  [ALERT] {row['ticker']}: {msg}")

    # 3. Technical Alerts (RSI)
    tech_df = pd.read_sql(f"SELECT ticker, rsi_14 FROM technical_indicators WHERE date = '{today}'", conn)
    for _, row in tech_df.iterrows():
        if pd.isna(row["rsi_14"]): continue
        if row["rsi_14"] <= ALERT_RSI_OVERSOLD:
            msg = f"RSI Oversold: {row['rsi_14']:.1f}"
            c.execute("""
                INSERT INTO alerts_log (ticker, alert_type, severity, message, value, threshold)
                VALUES (?,?,?,?,?,?)
            """, (row["ticker"], "RSI_OVERSOLD", "MEDIUM", msg, round(row["rsi_14"], 1), ALERT_RSI_OVERSOLD))
            alerts_fired += 1
            print(f"  [ALERT] {row['ticker']}: {msg}")
        elif row["rsi_14"] >= ALERT_RSI_OVERBOUGHT:
            msg = f"RSI Overbought: {row['rsi_14']:.1f}"
            c.execute("""
                INSERT INTO alerts_log (ticker, alert_type, severity, message, value, threshold)
                VALUES (?,?,?,?,?,?)
            """, (row["ticker"], "RSI_OVERBOUGHT", "LOW", msg, round(row["rsi_14"], 1), ALERT_RSI_OVERBOUGHT))
            alerts_fired += 1
            print(f"  [ALERT] {row['ticker']}: {msg}")

    conn.commit()
    conn.close()
    return alerts_fired

def get_unacknowledged_alerts() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM alerts_log WHERE acknowledged = 0 ORDER BY triggered_at DESC", conn)
    conn.close()
    return df

def acknowledge_alert(alert_id: int) -> None:
    conn = get_connection()
    conn.execute("UPDATE alerts_log SET acknowledged = 1 WHERE id = ?", (alert_id,))
    conn.commit()
    conn.close()

def run() -> None:
    print("=" * 60)
    print("  OBSIDIAN VECTOR — Alert Engine")
    print("=" * 60)
    count = generate_alerts()
    print(f"\n[vector_alerts] Complete. {count} alerts generated today.")

if __name__ == "__main__":
    run()
