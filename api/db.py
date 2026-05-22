from pathlib import Path
import sqlite3
from database.vector_database import init_db

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / 'database' / 'obsidian_vector.db'

init_db()


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn
