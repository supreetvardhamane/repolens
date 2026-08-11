import sqlite3
import json
import time
import os
from typing import Optional, Any

DB_PATH = os.path.join(os.path.dirname(__file__), "cache.db")

def init_db():
    """Ensure cache SQLite table exists."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cache (
            cache_key TEXT PRIMARY KEY,
            payload TEXT NOT NULL,
            fetched_at REAL NOT NULL
        );
    """)
    conn.commit()
    conn.close()

def get_cache(cache_key: str, max_age_seconds: int = 3600) -> Optional[Any]:
    """Retrieve payload from SQLite cache if not expired (default TTL 1 hr)."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT payload, fetched_at FROM cache WHERE cache_key = ?", (cache_key,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    payload_str, fetched_at = row
    if time.time() - fetched_at > max_age_seconds:
        return None

    try:
        return json.loads(payload_str)
    except Exception:
        return None

def set_cache(cache_key: str, data: Any):
    """Save payload to SQLite cache."""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    payload_str = json.dumps(data)
    now = time.time()
    cursor.execute("""
        INSERT OR REPLACE INTO cache (cache_key, payload, fetched_at)
        VALUES (?, ?, ?)
    """, (cache_key, payload_str, now))
    conn.commit()
    conn.close()
