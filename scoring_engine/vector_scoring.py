# ============================================================
# vector_scoring.py — Scoring Engine
# ============================================================
import numpy as np
import pandas as pd
from configs.settings import SCORE_WEIGHTS
from database.vector_database import get_connection

def percentile_score(series: pd.Series, ascending: bool = True) -> pd.Series:
    if series.empty or series.notna().sum() == 0:
        return pd.Series(50.0, index=series.index)
    ranks = series.rank(pct=True, ascending=ascending)
    return (ranks * 100).fillna(50.0)

def generate_scores() -> None:
    conn = get_connection()
    today = pd.Timestamp.now().strftime("%Y-%m-%d")

    fund_df = pd.read_sql("""
        SELECT * FROM fundamentals
        WHERE fetch_date = (SELECT MAX(fetch_date) FROM fundamentals)
    """, conn)
    tech_df = pd.read_sql("""
        SELECT * FROM technical_indicators
        WHERE date = (SELECT MAX(date) FROM technical_indicators)
    """, conn)
    master_df = pd.read_sql("SELECT ticker FROM stocks_master", conn)

    if tech_df.empty:
        print("[vector_scoring] Missing technical data.")
        conn.close()
        return

    df = master_df.merge(tech_df, on="ticker", how="left").merge(fund_df, on="ticker", how="left")

    df["valuation_score"] = (
        percentile_score(df["pe_ratio"], ascending=False) +
        percentile_score(df["pb_ratio"], ascending=False) +
        percentile_score(df["ev_ebitda"], ascending=False)
    ) / 3

    df["growth_score"] = (
        percentile_score(df["revenue_growth"], ascending=True) +
        percentile_score(df["earnings_growth"], ascending=True)
    ) / 2

    rsi_score = df["rsi_14"].apply(lambda x: 100 - abs(50 - x) * 2 if pd.notna(x) else 50)
    macd_score = percentile_score(df["macd_hist"], ascending=True)
    df["momentum_score"] = (rsi_score + macd_score) / 2

    margins = percentile_score(df["operating_margin"], ascending=True)
    roe = percentile_score(df["roe"], ascending=True)
    debt = percentile_score(df["debt_to_equity"], ascending=False)
    df["quality_score"] = (margins + roe + debt) / 3

    df["risk_score"] = percentile_score(df["atr_14"], ascending=False)

    # neutral policy score until policy engine refreshes
    df["policy_score"] = 50.0

    w = SCORE_WEIGHTS
    df["opportunity_score"] = (
        df["valuation_score"] * w["valuation"] +
        df["growth_score"] * w["growth"] +
        df["momentum_score"] * w["momentum"] +
        df["quality_score"] * w["quality"] +
        df["policy_score"] * w["policy_support"] +
        df["risk_score"] * w["risk"]
    ).fillna(50.0)

    def get_signal(score):
        if score >= 80: return "STRONG BUY"
        if score >= 65: return "BUY"
        if score >= 45: return "HOLD"
        if score >= 30: return "WATCH"
        return "AVOID"

    df["signal"] = df["opportunity_score"].apply(get_signal)

    cur = conn.cursor()
    cur.execute("DELETE FROM screening_scores WHERE score_date = ?", (today,))
    cur.executemany("""
        INSERT INTO screening_scores (
            ticker, score_date, valuation_score, growth_score, momentum_score,
            quality_score, policy_score, risk_score, opportunity_score, signal
        ) VALUES (?,?,?,?,?,?,?,?,?,?)
    """, [
        (
            r["ticker"], today, round(float(r["valuation_score"] or 50), 2), round(float(r["growth_score"] or 50), 2),
            round(float(r["momentum_score"] or 50), 2), round(float(r["quality_score"] or 50), 2),
            round(float(r["policy_score"] or 50), 2), round(float(r["risk_score"] or 50), 2),
            round(float(r["opportunity_score"] or 50), 2), r["signal"]
        )
        for _, r in df.dropna(subset=["ticker"]).iterrows()
        if pd.notna(r.get("opportunity_score"))
    ])
    conn.commit()
    conn.close()
    print(f"[vector_scoring] Scored {len(df)} tickers.")

def run() -> None:
    print("=" * 60)
    print("  OBSIDIAN VECTOR — Scoring Engine")
    print("=" * 60)
    generate_scores()
    print("[vector_scoring] Scoring complete.")

if __name__ == "__main__":
    run()
