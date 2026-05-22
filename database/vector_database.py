# ============================================================
# vector_database.py — Database Layer
# ============================================================
import os
import sqlite3
from contextlib import contextmanager
import pandas as pd

from configs.settings import DB_PATH


def get_connection() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=60)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA synchronous=NORMAL")
    return conn


@contextmanager
def db_cursor():
    conn = get_connection()
    cur = conn.cursor()
    try:
        yield conn, cur
        conn.commit()
    finally:
        conn.close()


def _ensure_column(c, table: str, column: str, ddl: str) -> None:
    info = c.execute(f"PRAGMA table_info({table})").fetchall()
    names = {row[1] for row in info}
    if column not in names:
        c.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


def init_db() -> None:
    with db_cursor() as (conn, c):
        c.execute("""CREATE TABLE IF NOT EXISTS stocks_master (
            ticker TEXT PRIMARY KEY,
            company_name TEXT,
            sector TEXT,
            industry TEXT,
            market_cap REAL,
            country TEXT,
            region TEXT,
            development_class TEXT,
            asset_class TEXT,
            website_url TEXT,
            exchange TEXT,
            source TEXT,
            is_active INTEGER DEFAULT 1,
            added_at TEXT DEFAULT (datetime('now'))
        )""")
        for col, ddl in [
            ('region', 'TEXT'), ('development_class', 'TEXT'), ('asset_class', 'TEXT'), ('website_url', 'TEXT'), ('source', 'TEXT'), ('is_active', 'INTEGER DEFAULT 1')
        ]:
            _ensure_column(c, 'stocks_master', col, ddl)

        c.execute("""CREATE TABLE IF NOT EXISTS price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            date TEXT NOT NULL,
            open REAL, high REAL, low REAL, close REAL,
            volume INTEGER, adj_close REAL,
            UNIQUE(ticker, date)
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS fundamentals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            fetch_date TEXT NOT NULL,
            pe_ratio REAL, pb_ratio REAL, ev_ebitda REAL,
            revenue REAL, revenue_growth REAL, earnings_growth REAL,
            gross_margin REAL, operating_margin REAL, net_margin REAL,
            roe REAL, debt_to_equity REAL, current_ratio REAL,
            free_cash_flow REAL, eps_ttm REAL, dividend_yield REAL,
            UNIQUE(ticker, fetch_date)
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS technical_indicators (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL, date TEXT NOT NULL,
            rsi_14 REAL, macd REAL, macd_signal REAL, macd_hist REAL,
            sma_50 REAL, sma_200 REAL, bb_upper REAL, bb_lower REAL,
            atr_14 REAL, volume_sma_20 REAL,
            UNIQUE(ticker, date)
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS screening_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL, score_date TEXT NOT NULL,
            valuation_score REAL, growth_score REAL, momentum_score REAL,
            quality_score REAL, policy_score REAL, risk_score REAL,
            opportunity_score REAL, signal TEXT,
            UNIQUE(ticker, score_date)
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS forecast_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL, forecast_date TEXT NOT NULL,
            horizon_days INTEGER NOT NULL,
            price_base REAL, price_bull REAL, price_bear REAL,
            current_price REAL, confidence REAL,
            forecast_status TEXT DEFAULT 'modeled',
            status_reason TEXT,
            model_name TEXT,
            source_mode TEXT,
            modeled_at TEXT,
            UNIQUE(ticker, forecast_date, horizon_days)
        )""")
        for col, ddl in [('forecast_status', "TEXT DEFAULT 'modeled'"), ('status_reason', 'TEXT'), ('model_name', 'TEXT'), ('source_mode', 'TEXT'), ('modeled_at', 'TEXT')]:
            _ensure_column(c, 'forecast_results', col, ddl)
        c.execute("""CREATE TABLE IF NOT EXISTS alerts_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT, alert_type TEXT, severity TEXT,
            message TEXT, value REAL, threshold REAL,
            triggered_at TEXT DEFAULT (datetime('now')),
            acknowledged INTEGER DEFAULT 0
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS alert_rules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            condition TEXT NOT NULL,
            threshold REAL NOT NULL,
            email TEXT NOT NULL,
            note TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS macro_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            series_id TEXT NOT NULL, date TEXT NOT NULL, value REAL,
            UNIQUE(series_id, date)
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS research_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            note_date TEXT DEFAULT (datetime('now')),
            title TEXT, content TEXT, tags TEXT
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS policy_signals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            signal_date TEXT NOT NULL,
            series_id TEXT, signal_type TEXT,
            description TEXT, sector_impact TEXT,
            score_impact REAL,
            UNIQUE(signal_date, series_id, signal_type)
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS watchlist_items (
            ticker TEXT PRIMARY KEY,
            added_at TEXT DEFAULT (datetime('now'))
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_time TEXT DEFAULT (datetime('now')),
            event_type TEXT NOT NULL,
            page_source TEXT,
            entity_type TEXT,
            entity_id TEXT,
            ticker TEXT,
            title TEXT,
            action TEXT NOT NULL,
            old_value TEXT,
            new_value TEXT,
            status TEXT DEFAULT 'ok',
            reason TEXT,
            metadata_json TEXT
        )""")
        for col, ddl in [
            ('page_source', 'TEXT'), ('entity_type', 'TEXT'), ('entity_id', 'TEXT'), ('ticker', 'TEXT'), ('title', 'TEXT'),
            ('old_value', 'TEXT'), ('new_value', 'TEXT'), ('status', "TEXT DEFAULT 'ok'"), ('reason', 'TEXT'), ('metadata_json', 'TEXT')
        ]:
            _ensure_column(c, 'activity_log', col, ddl)
        c.execute("""CREATE TABLE IF NOT EXISTS portfolio_positions (
            ticker TEXT PRIMARY KEY,
            shares REAL NOT NULL DEFAULT 0,
            average_cost REAL NOT NULL DEFAULT 0,
            updated_at TEXT DEFAULT (datetime('now'))
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS portfolio_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticker TEXT NOT NULL,
            side TEXT NOT NULL,
            shares REAL NOT NULL,
            price REAL NOT NULL,
            fee REAL DEFAULT 0,
            note TEXT,
            traded_at TEXT DEFAULT (datetime('now')),
            updated_at TEXT,
            external_ref TEXT
        )""")
        for col, ddl in [('updated_at', 'TEXT'), ('external_ref', 'TEXT')]:
            _ensure_column(c, 'portfolio_transactions', col, ddl)

        c.execute("CREATE INDEX IF NOT EXISTS idx_price_ticker_date ON price_history(ticker, date)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_tech_ticker_date ON technical_indicators(ticker, date)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_scores_ticker_date ON screening_scores(ticker, score_date)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_master_region ON stocks_master(region)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_master_country ON stocks_master(country)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_master_asset_class ON stocks_master(asset_class)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_forecast_ticker_date ON forecast_results(ticker, forecast_date, horizon_days)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_portfolio_transactions_ticker_date ON portfolio_transactions(ticker, traded_at)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_activity_event_time ON activity_log(event_time DESC)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_activity_ticker ON activity_log(ticker)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_activity_type ON activity_log(event_type)")


def query_df(sql: str, params: tuple = ()) -> pd.DataFrame:
    conn = get_connection()
    try:
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print(f"[vector_database] DB initialized at: {DB_PATH}")
