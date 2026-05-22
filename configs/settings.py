# ============================================================
# settings.py — Project Obsidian Vector Configuration
# ============================================================
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = str(BASE_DIR / "database" / "obsidian_vector.db")
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
EXTERNAL_DATA_DIR = DATA_DIR / "external"
CONFIG_DIR = BASE_DIR / "configs"
RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
EXTERNAL_DATA_DIR.mkdir(parents=True, exist_ok=True)
CONFIG_DIR.mkdir(parents=True, exist_ok=True)

# Universe controls
# watchlist          -> curated core names only
# us_large_cap       -> S&P 500 + Nasdaq-100 + Dow 30 + watchlist
# expanded_us        -> adds official NasdaqTrader listings to large cap universe
# us_all             -> adds SEC company tickers for broad US coverage
# global_ai          -> curated global AI / semiconductor / software names
# global_developed   -> developed-market oriented list + broad free symbol sources
# global_emerging    -> emerging-market oriented technology universe
# global_max         -> best-effort maximum free universe from all approved sources
UNIVERSE_MODE = os.getenv("OV_UNIVERSE_MODE", "global_max").lower()
MAX_TICKERS = int(os.getenv("OV_MAX_TICKERS", "12000"))
PRICE_BATCH_SIZE = int(os.getenv("OV_PRICE_BATCH_SIZE", "75"))
FUNDAMENTAL_LIMIT = int(os.getenv("OV_FUNDAMENTAL_LIMIT", "1200"))
METADATA_LIMIT = int(os.getenv("OV_METADATA_LIMIT", "2500"))
UNIVERSE_CACHE_TTL_HOURS = int(os.getenv("OV_UNIVERSE_CACHE_TTL_HOURS", "24"))
HTTP_USER_AGENT = os.getenv("OV_HTTP_USER_AGENT", "ObsidianVector/1.0 research@local")

STATIC_WATCHLIST = [
    "NVDA","MSFT","GOOGL","AMD","META","PLTR","TSM","AVGO","ASML","SMCI",
    "ARM","INTC","QCOM","CRM","NOW","SNOW","DDOG","NET","CRWD","AMZN",
    "ADBE","PANW","MU","ANET","ORCL","NFLX","SHOP","IBM","SAP","SONY",
]

GLOBAL_TECH_LEADERS = [
    "TSM", "ASML", "SONY", "SAP", "BABA", "TCEHY", "INFY", "ADYEN.AS", "0700.HK",
    "005930.KS", "6758.T", "9984.T", "8035.T", "6861.T", "NVDA", "AMD", "AVGO", "ARM", "MU",
    "MELI", "NVO", "SE", "SHOP", "CDNS", "SNPS", "PANW"
]

EMERGING_MARKET_TECH = [
    "TSM", "INFY", "MELI", "NIO", "PDD", "BIDU", "BABA", "TCEHY", "BYDDY", "JD",
    "WIT", "HDB", "ITUB", "NU", "SEA", "CPNG", "YMM", "QFIN", "ZIJMY", "GDS"
]

DEVELOPED_MARKET_TECH = [
    "NVDA", "MSFT", "GOOGL", "AMD", "AVGO", "ASML", "SAP", "SONY", "SHOP", "ADYEN.AS",
    "005930.KS", "6758.T", "8035.T", "6861.T", "CSU.TO", "ROG.SW"
]

PRICE_HISTORY_PERIOD = os.getenv("OV_PRICE_HISTORY_PERIOD", "2y")
PRICE_HISTORY_INTERVAL = os.getenv("OV_PRICE_HISTORY_INTERVAL", "1d")
ALPHA_VANTAGE_KEY = os.getenv("ALPHA_VANTAGE_KEY", "demo")

FRED_SERIES = {
    "fed_rate": "FEDFUNDS",
    "cpi": "CPIAUCSL",
    "unemployment": "UNRATE",
    "gdp_growth": "A191RL1Q225SBEA",
    "ten_yr_yield": "GS10",
}

SCORE_WEIGHTS = {
    "valuation": 0.20,
    "growth": 0.20,
    "momentum": 0.20,
    "quality": 0.15,
    "policy_support": 0.15,
    "risk": 0.10,
}

ALERT_SCORE_SPIKE = 75
ALERT_PRICE_MOVE_PCT = 5.0
ALERT_RSI_OVERSOLD = 30
ALERT_RSI_OVERBOUGHT = 70

FORECAST_HORIZONS = [30, 60, 90]
FORECAST_FEATURES = [
    "close", "rsi_14", "macd_hist", "sma_50", "sma_200", "atr_14",
    "pe_ratio", "revenue_growth", "operating_margin", "opportunity_score",
]

SCHEDULE_INTERVAL_HOURS = int(os.getenv("OV_SCHEDULE_INTERVAL_HOURS", "4"))
PRICE_REFRESH_MINUTES = int(os.getenv("OV_PRICE_REFRESH_MINUTES", "30"))
FORECAST_REFRESH_HOURS = int(os.getenv("OV_FORECAST_REFRESH_HOURS", "8"))
MACRO_REFRESH_HOURS = int(os.getenv("OV_MACRO_REFRESH_HOURS", "24"))
FUNDAMENTAL_REFRESH_HOURS = int(os.getenv("OV_FUNDAMENTAL_REFRESH_HOURS", "24"))
