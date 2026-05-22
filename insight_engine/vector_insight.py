# ============================================================
# vector_insight.py — Insight Engine
# PROJECT OBSIDIAN VECTOR — SURVEILLANCE ENGINE
# ============================================================

import sys
import os
import pandas as pd
import sqlite3

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database.vector_database import get_connection

def add_note(ticker: str, title: str, content: str, tags: str = "") -> int:
    """Add a new analyst research note."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO research_notes (ticker, title, content, tags)
        VALUES (?,?,?,?)
    """, (ticker, title, content, tags))
    conn.commit()
    note_id = c.lastrowid
    conn.close()
    print(f"[vector_insight] Added note {note_id} for {ticker}")
    return note_id

def get_notes(ticker: str = None) -> pd.DataFrame:
    """Retrieve all notes, optionally filtered by ticker."""
    conn = get_connection()
    query = "SELECT * FROM research_notes ORDER BY note_date DESC"
    params = ()
    if ticker:
        query = "SELECT * FROM research_notes WHERE ticker = ? ORDER BY note_date DESC"
        params = (ticker,)
        
    df = pd.read_sql(query, conn, params=params)
    conn.close()
    return df

def delete_note(note_id: int) -> None:
    """Delete a note by ID."""
    conn = get_connection()
    conn.execute("DELETE FROM research_notes WHERE id = ?", (note_id,))
    conn.commit()
    conn.close()
    print(f"[vector_insight] Deleted note {note_id}")

def get_recent_insights(limit: int = 5) -> pd.DataFrame:
    """Get the most recent system-wide insights."""
    conn = get_connection()
    df = pd.read_sql(f"""
        SELECT ticker, note_date, title, tags
        FROM research_notes 
        ORDER BY note_date DESC LIMIT {limit}
    """, conn)
    conn.close()
    return df

def run() -> None:
    print("=" * 60)
    print("  OBSIDIAN VECTOR — Insight Engine")
    print("=" * 60)
    notes = get_notes()
    print(f"\n[vector_insight] System currently contains {len(notes)} research notes.")

if __name__ == "__main__":
    run()
