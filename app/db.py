import os, sqlite3
from contextlib import contextmanager
DB_PATH = os.environ.get("DB_PATH", "data/store_intel.db")
SCHEMA = """
CREATE TABLE IF NOT EXISTS events(
 event_id TEXT PRIMARY KEY, store_id TEXT NOT NULL, camera_id TEXT NOT NULL, visitor_id TEXT NOT NULL,
 event_type TEXT NOT NULL, timestamp TEXT NOT NULL, zone_id TEXT, dwell_ms INTEGER NOT NULL,
 is_staff INTEGER NOT NULL, confidence REAL NOT NULL, metadata_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_store_ts ON events(store_id, timestamp);
CREATE INDEX IF NOT EXISTS idx_events_visitor ON events(visitor_id);
"""
@contextmanager
def conn():
    try:
        os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
        c=sqlite3.connect(DB_PATH)
        c.row_factory=sqlite3.Row
        c.executescript(SCHEMA)
        yield c
        c.commit()
    except sqlite3.Error as e:
        raise RuntimeError(f"database_unavailable: {e}")
    finally:
        try: c.close()
        except Exception: pass
