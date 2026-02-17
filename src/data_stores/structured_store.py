"""
Structured data store: user profiles (demographics) and booking/transaction history.

Uses SQLite (data/bookings.db). Supports session/user resolution so returning
users can be recognized by session_id and their profile and history loaded.
"""

import sqlite3
from pathlib import Path
from typing import Optional, List, Tuple, Any

# Resolve project root and data dir (same pattern as tips_store)
_THIS_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _THIS_DIR.parent.parent
_DATA_DIR = _PROJECT_ROOT / "data"
_DB_PATH = _DATA_DIR / "bookings.db"


def _get_connection() -> sqlite3.Connection:
    """Return a connection to the SQLite database. Creates data dir and DB if needed."""
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables and seed sample data if they do not exist."""
    conn = _get_connection()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS user_profiles (
                user_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                preferred_airports TEXT,
                cabin_class TEXT,
                loyalty_tier TEXT,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS bookings (
                booking_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                origin TEXT NOT NULL,
                destination TEXT NOT NULL,
                departure_date TEXT NOT NULL,
                amount_real REAL NOT NULL,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES user_profiles(user_id)
            );

            CREATE TABLE IF NOT EXISTS session_user_mapping (
                session_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES user_profiles(user_id)
            );
        """)
        conn.commit()

        # Seed sample data only if tables are empty
        cur = conn.execute("SELECT COUNT(*) FROM user_profiles")
        if cur.fetchone()[0] == 0:
            conn.executescript("""
                INSERT INTO user_profiles (user_id, name, preferred_airports, cabin_class, loyalty_tier)
                VALUES
                    ('user_001', 'Alex Rivera', 'JFK,LGA', 'economy', 'silver'),
                    ('user_002', 'Jordan Lee', 'LAX,SFO', 'business', 'gold'),
                    ('user_003', 'Sam Chen', 'ORD,MDW', 'economy', 'basic');

                INSERT INTO bookings (booking_id, user_id, origin, destination, departure_date, amount_real)
                VALUES
                    ('bk_001', 'user_001', 'JFK', 'LAX', '2025-01-15', 289.00),
                    ('bk_002', 'user_001', 'LAX', 'JFK', '2025-02-20', 312.50),
                    ('bk_003', 'user_002', 'SFO', 'JFK', '2025-01-10', 890.00),
                    ('bk_004', 'user_002', 'LAX', 'ORD', '2025-03-01', 420.00),
                    ('bk_005', 'user_003', 'ORD', 'DEN', '2025-02-05', 195.00);

                INSERT INTO session_user_mapping (session_id, user_id)
                VALUES
                    ('cli-session', 'user_001'),
                    ('default', 'user_002');
            """)
            conn.commit()
    finally:
        conn.close()


def resolve_user_from_session(session_id: str) -> Optional[str]:
    """Return user_id for the given session_id, or None if not mapped."""
    if not session_id or not session_id.strip():
        return None
    conn = _get_connection()
    try:
        row = conn.execute(
            "SELECT user_id FROM session_user_mapping WHERE session_id = ?",
            (session_id.strip(),),
        ).fetchone()
        return row["user_id"] if row else None
    finally:
        conn.close()


def get_user_profile_row(user_id: str) -> Optional[dict]:
    """Return profile row as dict for user_id, or None."""
    conn = _get_connection()
    try:
        row = conn.execute(
            "SELECT user_id, name, preferred_airports, cabin_class, loyalty_tier FROM user_profiles WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_user_bookings_list(user_id: str) -> List[dict]:
    """Return list of booking rows as dicts for user_id."""
    conn = _get_connection()
    try:
        rows = conn.execute(
            "SELECT booking_id, user_id, origin, destination, departure_date, amount_real, created_at FROM bookings WHERE user_id = ? ORDER BY departure_date DESC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_user_spending(user_id: str) -> Tuple[float, int]:
    """Return (total_amount, booking_count) for user_id."""
    conn = _get_connection()
    try:
        row = conn.execute(
            "SELECT COALESCE(SUM(amount_real), 0) AS total, COUNT(*) AS cnt FROM bookings WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        return (row["total"] or 0.0, row["cnt"] or 0)
    finally:
        conn.close()


# --- LangChain tools (exposed to the travel agent) ---



def _resolve_user(user_id: Optional[str], session_id: Optional[str]) -> Optional[str]:
    """Resolve user_id from explicit id or from session_id (returning user)."""
    if user_id and str(user_id).strip():
        return str(user_id).strip()
    if session_id and str(session_id).strip():
        return resolve_user_from_session(str(session_id).strip())
    return None


def get_user_profile_response(
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
) -> str:
    """Get a user's profile as formatted text. Used by tools.py."""
    init_db()
    uid = _resolve_user(user_id, session_id)
    if not uid:
        return "No user specified. Provide user_id or session_id (e.g. from conversation context) to look up a profile."
    profile = get_user_profile_row(uid)
    if not profile:
        return f"No profile found for user_id={uid}."
    return (
        f"Profile: {profile['name']} (user_id={profile['user_id']}). "
        f"Preferred airports: {profile['preferred_airports'] or 'not set'}. "
        f"Cabin class: {profile['cabin_class'] or 'not set'}. "
        f"Loyalty tier: {profile['loyalty_tier'] or 'basic'}."
    )


def get_user_bookings_response(
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
) -> str:
    """Get a user's past bookings as formatted text. Used by tools.py."""
    init_db()
    uid = _resolve_user(user_id, session_id)
    if not uid:
        return "No user specified. Provide user_id or session_id to look up bookings."
    bookings = get_user_bookings_list(uid)
    if not bookings:
        return f"No past bookings found for user_id={uid}."
    lines = []
    for b in bookings:
        lines.append(
            f"  - {b['booking_id']}: {b['origin']} → {b['destination']} on {b['departure_date']} (${b['amount_real']:.2f})"
        )
    return "Past bookings:\n" + "\n".join(lines)


def get_user_spending_summary_response(
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
) -> str:
    """Get a user's spending summary as formatted text. Used by tools.py."""
    init_db()
    uid = _resolve_user(user_id, session_id)
    if not uid:
        return "No user specified. Provide user_id or session_id to look up spending."
    total, count = get_user_spending(uid)
    return f"Spending summary for user_id={uid}: {count} booking(s), total ${total:.2f}."
