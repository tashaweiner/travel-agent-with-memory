"""
Memory layer for the travel agent: store and recall facts per session.

Uses a help_desk-style table (like Message: ticket_id/role/content) with
session_id as scope. Table lives in data/memory.db (decoupled from bookings).
"""

import sqlite3
from pathlib import Path
from typing import Optional

_THIS_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _THIS_DIR.parent.parent
_DATA_DIR = _PROJECT_ROOT / "data"
_DB_PATH = _DATA_DIR / "memory.db"


def _get_connection() -> sqlite3.Connection:
    """Return a connection to the SQLite database. Creates data dir and DB if needed."""
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create memory_entries table if it does not exist (help_desk-style: id, session_id, key, content, created_at, updated_at)."""
    conn = _get_connection()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS memory_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                key TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now')),
                updated_at TEXT DEFAULT (datetime('now')),
                UNIQUE(session_id, key)
            );
            CREATE INDEX IF NOT EXISTS idx_memory_entries_session_id ON memory_entries(session_id);
        """)
        conn.commit()
    finally:
        conn.close()


def store_fact(session_id: str, key: str, content: str) -> str:
    """
    Store or update a fact for the given session (upsert by session_id + key).
    Returns a short confirmation message for the agent.
    """
    if not session_id or not session_id.strip():
        return "Cannot store fact: session_id is required."
    if not key or not key.strip():
        return "Cannot store fact: key is required."
    init_db()
    conn = _get_connection()
    try:
        conn.execute(
            """
            INSERT INTO memory_entries (session_id, key, content, created_at, updated_at)
            VALUES (?, ?, ?, datetime('now'), datetime('now'))
            ON CONFLICT(session_id, key) DO UPDATE SET
                content = excluded.content,
                updated_at = datetime('now')
            """,
            (session_id.strip(), key.strip(), content.strip()),
        )
        conn.commit()
        return f"Stored fact: {key.strip()}={content.strip()!r} for this session."
    finally:
        conn.close()


def recall_facts(session_id: str) -> str:
    """
    Retrieve all stored facts for the given session.
    Returns formatted text for the agent (or a message if none).
    """
    if not session_id or not session_id.strip():
        return "No session_id provided; cannot recall facts."
    init_db()
    conn = _get_connection()
    try:
        rows = conn.execute(
            """
            SELECT key, content, created_at, updated_at
            FROM memory_entries
            WHERE session_id = ?
            ORDER BY key
            """,
            (session_id.strip(),),
        ).fetchall()
        if not rows:
            return "No stored facts for this session."
        lines = []
        for r in rows:
            lines.append(f"  - {r['key']}: {r['content']}")
        return "Stored facts for this session:\n" + "\n".join(lines)
    finally:
        conn.close()


def get_session_summary(session_id: str) -> Optional[str]:
    """
    Retrieve the last session summary for the given session, if any.
    The summary is stored with key 'last_session_summary'.
    Returns None if no summary exists for this session.
    """
    if not session_id or not session_id.strip():
        return None
    init_db()
    conn = _get_connection()
    try:
        row = conn.execute(
            """
            SELECT content
            FROM memory_entries
            WHERE session_id = ? AND key = 'last_session_summary'
            ORDER BY updated_at DESC
            LIMIT 1
            """,
            (session_id.strip(),),
        ).fetchone()
        return row["content"] if row else None
    finally:
        conn.close()
