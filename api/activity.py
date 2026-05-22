import json
from typing import Any

from api.db import get_connection


def _safe_json(value: Any) -> str | None:
    if value is None:
        return None
    try:
        return json.dumps(value, default=str)
    except Exception:
        return json.dumps(str(value))


def log_activity(*, event_type: str, action: str, page_source: str | None = None, entity_type: str | None = None, entity_id: str | int | None = None, ticker: str | None = None, title: str | None = None, old_value: Any = None, new_value: Any = None, status: str = "ok", reason: str | None = None, metadata: Any = None) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO activity_log (event_type, page_source, entity_type, entity_id, ticker, title, action, old_value, new_value, status, reason, metadata_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_type,
                page_source,
                entity_type,
                str(entity_id) if entity_id is not None else None,
                ticker.upper() if ticker else None,
                title,
                action,
                _safe_json(old_value),
                _safe_json(new_value),
                status,
                reason,
                _safe_json(metadata),
            ),
        )
        conn.commit()
    finally:
        conn.close()
