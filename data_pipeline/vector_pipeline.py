# ============================================================
# vector_pipeline.py — Data Cleaning & Normalization
# ============================================================
import pandas as pd
from database.vector_database import get_connection

def clean_price_history() -> None:
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM price_history", conn)
    if df.empty:
        print("[vector_pipeline] price_history empty; skipping.")
        conn.close()
        return
    original_count = len(df)
    df = df[df["close"].notna() & (df["close"] > 0)]
    df.drop_duplicates(subset=["ticker", "date"], keep="last", inplace=True)
    df["volume"] = df["volume"].fillna(0).clip(lower=0)
    cur = conn.cursor()
    cur.execute("DELETE FROM price_history")
    cur.executemany("""
        INSERT INTO price_history (ticker, date, open, high, low, close, volume, adj_close)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        (r["ticker"], r["date"], r["open"], r["high"], r["low"], r["close"], int(r["volume"]), r["adj_close"])
        for _, r in df.iterrows()
    ])
    conn.commit()
    conn.close()
    print(f"[vector_pipeline] Cleaned price_history: {original_count} -> {len(df)}")

def clean_fundamentals() -> None:
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM fundamentals", conn)
    if df.empty:
        print("[vector_pipeline] fundamentals empty; skipping.")
        conn.close()
        return
    numeric_cols = [
        "pe_ratio","pb_ratio","ev_ebitda","revenue_growth","earnings_growth",
        "gross_margin","operating_margin","net_margin","roe","debt_to_equity","current_ratio"
    ]
    for col in numeric_cols:
        if col in df.columns and df[col].notna().any():
            p1, p99 = df[col].quantile(0.01), df[col].quantile(0.99)
            df[col] = df[col].clip(lower=p1, upper=p99)
    cur = conn.cursor()
    cur.execute("DELETE FROM fundamentals")
    cur.executemany("""
        INSERT INTO fundamentals (
            ticker, fetch_date, pe_ratio, pb_ratio, ev_ebitda,
            revenue, revenue_growth, earnings_growth,
            gross_margin, operating_margin, net_margin,
            roe, debt_to_equity, current_ratio,
            free_cash_flow, eps_ttm, dividend_yield
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, [
        (
            r["ticker"], r["fetch_date"], r.get("pe_ratio"), r.get("pb_ratio"), r.get("ev_ebitda"),
            r.get("revenue"), r.get("revenue_growth"), r.get("earnings_growth"),
            r.get("gross_margin"), r.get("operating_margin"), r.get("net_margin"),
            r.get("roe"), r.get("debt_to_equity"), r.get("current_ratio"),
            r.get("free_cash_flow"), r.get("eps_ttm"), r.get("dividend_yield")
        )
        for _, r in df.iterrows()
    ])
    conn.commit()
    conn.close()
    print(f"[vector_pipeline] Cleaned fundamentals: {len(df)} rows")

def run() -> None:
    print("=" * 60)
    print("  OBSIDIAN VECTOR — Data Cleaner")
    print("=" * 60)
    clean_price_history()
    clean_fundamentals()
    print("[vector_pipeline] Cleaning complete.")

if __name__ == "__main__":
    run()
