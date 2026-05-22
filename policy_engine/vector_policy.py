# ============================================================
# vector_policy.py — Policy Signal Engine
# PROJECT OBSIDIAN VECTOR — SURVEILLANCE ENGINE
# ============================================================

import sys
import os
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from configs.settings import FRED_SERIES
from database.vector_database import get_connection

def _analyze_trend(df: pd.DataFrame, window: int = 3) -> str:
    """Returns 'UP', 'DOWN', or 'FLAT' based on the last N observations."""
    if len(df) < window + 1: return "FLAT"
    recent = df.tail(window)["value"].values
    if all(x < y for x, y in zip(recent, recent[1:])): return "UP"
    if all(x > y for x, y in zip(recent, recent[1:])): return "DOWN"
    return "MIXED"

def generate_policy_signals() -> int:
    conn = get_connection()
    c = conn.cursor()
    today = pd.Timestamp.now().strftime("%Y-%m-%d")
    
    # 1. Load macro data
    df = pd.read_sql("SELECT * FROM macro_data ORDER BY date", conn)
    if df.empty:
        print("[vector_policy] Warning: No macro data found. Skipping.")
        return 0

    print("[vector_policy] Generating policy and macro signals...")
    c.execute("DELETE FROM policy_signals WHERE signal_date = ?", (today,))
    
    signals_generated = 0
    total_policy_impact = 0.0

    # A: Fed Funds Rate Analysis
    fed_id = FRED_SERIES["fed_rate"]
    fed_df = df[df["series_id"] == fed_id]
    if not fed_df.empty:
        current = fed_df["value"].iloc[-1]
        trend = _analyze_trend(fed_df)
        
        if trend == "UP":
            impact, msg = -10.0, f"Rate hike cycle detected (Current: {current}%)."
        elif trend == "DOWN":
            impact, msg = 15.0, f"Rate cut cycle detected (Current: {current}%). Tailwind for tech."
        else:
            impact, msg = 0.0, f"Rates hold steady (Current: {current}%)."
            
        total_policy_impact += impact
        c.execute("""
            INSERT INTO policy_signals (signal_date, series_id, signal_type, description, sector_impact, score_impact)
            VALUES (?,?,?,?,?,?)
        """, (today, fed_id, "INTEREST_RATE", msg, "Technology", impact))
        signals_generated += 1
        print(f"  [OK] Rates: {msg}")

    # B: CPI / Inflation Analysis
    cpi_id = FRED_SERIES["cpi"]
    cpi_df = df[df["series_id"] == cpi_id]
    if not cpi_df.empty:
        trend = _analyze_trend(cpi_df)
        if trend == "UP":
            impact, msg = -5.0, "Inflation rising. Margin pressure possible."
        else:
            impact, msg = 5.0, "Inflation cooling or flat. Positive for growth valuations."
            
        total_policy_impact += impact
        c.execute("""
            INSERT INTO policy_signals (signal_date, series_id, signal_type, description, sector_impact, score_impact)
            VALUES (?,?,?,?,?,?)
        """, (today, cpi_id, "INFLATION", msg, "Technology", impact))
        signals_generated += 1
        print(f"  [OK] CPI:   {msg}")

    # 2. Update Vector Scoring
    # Push the aggregate macro score impact to the `screening_scores` table
    # Base neutral policy score is 50. Range is capped [0, 100].
    new_policy_score = max(0.0, min(100.0, 50.0 + total_policy_impact))
    
    # Update today's scores
    c.execute("""
        UPDATE screening_scores
        SET policy_score = ?,
            opportunity_score = (
                valuation_score * 0.20 +
                growth_score * 0.20 +
                momentum_score * 0.20 +
                quality_score * 0.15 +
                ? * 0.15 +
                risk_score * 0.10
            )
        WHERE score_date = ?
    """, (new_policy_score, new_policy_score, today))
    
    print(f"  [->] Updated baseline policy score for Technology sector to {new_policy_score:.1f}")

    conn.commit()
    conn.close()
    return signals_generated

def run() -> None:
    print("=" * 60)
    print("  OBSIDIAN VECTOR — Policy Signal Engine")
    print("=" * 60)
    count = generate_policy_signals()
    print(f"\n[vector_policy] Generated {count} macro policy signals.")

if __name__ == "__main__":
    run()
