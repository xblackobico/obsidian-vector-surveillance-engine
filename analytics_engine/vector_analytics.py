# ============================================================
# vector_analytics.py — Analytics Engine
# PROJECT OBSIDIAN VECTOR — SURVEILLANCE ENGINE
# ============================================================

import sys
import os
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.vector_database import get_connection

def compute_technical_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Compute RSI, MACD, Bollinger Bands, ATR, and SMAs."""
    df = df.sort_values(by="date").copy()
    close = df["close"]

    # Simple Moving Averages
    df["sma_50"] = close.rolling(window=50).mean()
    df["sma_200"] = close.rolling(window=200).mean()

    # RSI (14-day)
    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df["rsi_14"] = 100 - (100 / (1 + rs))

    # MACD (12, 26, 9)
    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()
    df["macd"] = ema_12 - ema_26
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["macd_hist"] = df["macd"] - df["macd_signal"]

    # Bollinger Bands (20-day, 2 std)
    sma_20 = close.rolling(window=20).mean()
    std_20 = close.rolling(window=20).std()
    df["bb_upper"] = sma_20 + (std_20 * 2)
    df["bb_lower"] = sma_20 - (std_20 * 2)

    # ATR (14-day)
    high_low = df["high"] - df["low"]
    high_close = np.abs(df["high"] - close.shift())
    low_close = np.abs(df["low"] - close.shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    df["atr_14"] = true_range.rolling(14).mean()

    # Volume SMA
    df["volume_sma_20"] = df["volume"].rolling(window=20).mean()

    return df

def run_technical_analytics() -> int:
    conn = get_connection()
    c = conn.cursor()
    c.execute("DELETE FROM technical_indicators")
    
    price_df = pd.read_sql("SELECT * FROM price_history ORDER BY ticker, date", conn)
    total_rows = 0

    print("[vector_analytics] Computing technical indicators...")
    for ticker, group in price_df.groupby("ticker"):
        if len(group) < 20: 
            continue
        
        tech_df = compute_technical_indicators(group)
        # Only keep rows where mostly all indicators are calculated (skip initial nan window)
        tech_df = tech_df.dropna(subset=["rsi_14", "macd", "bb_upper"])
        
        for _, row in tech_df.iterrows():
            c.execute("""
                INSERT INTO technical_indicators (
                    ticker, date, rsi_14, macd, macd_signal, macd_hist,
                    sma_50, sma_200, bb_upper, bb_lower, atr_14, volume_sma_20
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """, (
                ticker, row["date"],
                row.get("rsi_14"), row.get("macd"), row.get("macd_signal"), row.get("macd_hist"),
                row.get("sma_50"), row.get("sma_200"), row.get("bb_upper"), row.get("bb_lower"),
                row.get("atr_14"), row.get("volume_sma_20")
            ))
        total_rows += len(tech_df)
        print(f"  [OK] {ticker}: {len(tech_df)} records")

    conn.commit()
    conn.close()
    return total_rows

def run() -> None:
    print("=" * 60)
    print("  OBSIDIAN VECTOR — Analytics Engine")
    print("=" * 60)
    total = run_technical_analytics()
    print(f"\n[vector_analytics] Processed {total} technical daily records.")

if __name__ == "__main__":
    run()
