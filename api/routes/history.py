import json

from fastapi import APIRouter, Query

from api.db import get_connection

router = APIRouter(prefix='/history', tags=['history'])


def _parse_json(value):
    if not value:
        return None
    try:
        return json.loads(value)
    except Exception:
        return value


@router.get('')
def list_history(event_type: str | None = None, ticker: str | None = None, action: str | None = None, page_source: str | None = None, limit: int = Query(default=200, ge=1, le=1000)):
    conn = get_connection()
    sql = "SELECT * FROM activity_log WHERE 1=1"
    params = []
    if event_type:
        sql += " AND event_type=?"
        params.append(event_type)
    if ticker:
        sql += " AND ticker=?"
        params.append(ticker.upper())
    if action:
        sql += " AND action=?"
        params.append(action)
    if page_source:
        sql += " AND page_source=?"
        params.append(page_source)
    sql += " ORDER BY event_time DESC, id DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(sql, params).fetchall()

    counts = conn.execute("SELECT event_type, COUNT(*) as count FROM activity_log GROUP BY event_type ORDER BY count DESC").fetchall()
    recent_failures = conn.execute("SELECT COUNT(*) FROM activity_log WHERE status != 'ok' AND event_time >= datetime('now', '-7 day')").fetchone()[0]
    total_events = conn.execute("SELECT COUNT(*) FROM activity_log").fetchone()[0]
    last_event = conn.execute("SELECT MAX(event_time) FROM activity_log").fetchone()[0]
    conn.close()

    items = []
    for row in rows:
        item = dict(row)
        item['old_value'] = _parse_json(item.get('old_value'))
        item['new_value'] = _parse_json(item.get('new_value'))
        item['metadata_json'] = _parse_json(item.get('metadata_json'))
        items.append(item)
    return {
        'items': items,
        'summary': {
            'total_events': total_events,
            'recent_failures': recent_failures,
            'last_event_time': last_event,
            'event_types': [dict(r) for r in counts],
        },
    }
