from fastapi import APIRouter
from pydantic import BaseModel
from api.db import get_connection
from api.activity import log_activity

router = APIRouter(prefix='/research', tags=['research'])

class ResearchNoteIn(BaseModel):
    ticker: str
    title: str
    content: str
    tags: str | None = None

@router.get('')
def list_notes(ticker: str | None = None):
    conn = get_connection()
    if ticker:
        rows = conn.execute('SELECT * FROM research_notes WHERE ticker=? ORDER BY note_date DESC', (ticker.upper(),)).fetchall()
    else:
        rows = conn.execute('SELECT * FROM research_notes ORDER BY note_date DESC LIMIT 200').fetchall()
    conn.close()
    return {'items': [dict(r) for r in rows]}

@router.post('')
def add_note(payload: ResearchNoteIn):
    conn = get_connection()
    cursor = conn.execute('INSERT INTO research_notes (ticker, title, content, tags) VALUES (?, ?, ?, ?)', (payload.ticker.upper(), payload.title, payload.content, payload.tags))
    note_id = cursor.lastrowid
    conn.commit()
    conn.close()
    log_activity(event_type='research', action='created', page_source='research', entity_type='research_note', entity_id=note_id, ticker=payload.ticker, title=payload.title, new_value=payload.model_dump())
    return {'status': 'created'}

@router.put('/{note_id}')
def update_note(note_id: int, payload: ResearchNoteIn):
    conn = get_connection()
    old_row = conn.execute('SELECT * FROM research_notes WHERE id=?', (note_id,)).fetchone()
    conn.execute('UPDATE research_notes SET ticker=?, title=?, content=?, tags=? WHERE id=?', (payload.ticker.upper(), payload.title, payload.content, payload.tags, note_id))
    conn.commit()
    conn.close()
    log_activity(event_type='research', action='updated', page_source='research', entity_type='research_note', entity_id=note_id, ticker=payload.ticker, title=payload.title, old_value=dict(old_row) if old_row else None, new_value=payload.model_dump())
    return {'status': 'updated'}

@router.delete('/{note_id}')
def delete_note(note_id: int):
    conn = get_connection()
    old_row = conn.execute('SELECT * FROM research_notes WHERE id=?', (note_id,)).fetchone()
    conn.execute('DELETE FROM research_notes WHERE id=?', (note_id,))
    conn.commit()
    conn.close()
    log_activity(event_type='research', action='deleted', page_source='research', entity_type='research_note', entity_id=note_id, ticker=(old_row['ticker'] if old_row else None), title=(old_row['title'] if old_row else 'Research note deleted'), old_value=dict(old_row) if old_row else None)
    return {'status': 'deleted'}
