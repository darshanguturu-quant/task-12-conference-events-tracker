"""SQLite database initialization and connection management."""

from pathlib import Path
import sqlite3
from typing import Optional

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS events (
    event_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    website_url TEXT NOT NULL,
    city TEXT,
    country TEXT,
    venue TEXT,
    is_virtual INTEGER DEFAULT 0,
    topics_json TEXT,
    event_type TEXT DEFAULT 'Conference',
    start_date TEXT,
    end_date TEXT,
    sponsorship_deadline TEXT,
    source_url TEXT NOT NULL,
    extraction_confidence REAL DEFAULT 1.0,
    last_verified_timestamp TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cfp_records (
    event_id TEXT PRIMARY KEY,
    cfp_url TEXT,
    deadline TEXT,
    status TEXT DEFAULT 'OPEN',
    submission_format TEXT,
    FOREIGN KEY (event_id) REFERENCES events (event_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS sponsorship_tiers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL,
    tier_name TEXT NOT NULL,
    price_usd REAL,
    perks_json TEXT,
    is_available INTEGER DEFAULT 1,
    FOREIGN KEY (event_id) REFERENCES events (event_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS form_submissions (
    draft_id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    event_name TEXT NOT NULL,
    form_type TEXT NOT NULL,
    fields_json TEXT NOT NULL,
    speaker_id TEXT,
    talk_id TEXT,
    sponsorship_tier TEXT,
    status TEXT NOT NULL DEFAULT 'PENDING_HUMAN_APPROVAL',
    human_approver TEXT,
    approved_at TEXT,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (event_id) REFERENCES events (event_id)
);

CREATE INDEX IF NOT EXISTS idx_events_start_date ON events(start_date);
CREATE INDEX IF NOT EXISTS idx_cfp_deadline ON cfp_records(deadline);
"""


class DatabaseManager:
    """Manages SQLite connection lifecycle and schema setup."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_schema()

    def get_connection(self) -> sqlite3.Connection:
        """Create and configure a SQLite connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _initialize_schema(self) -> None:
        """Apply idempotent DDL migration."""
        with self.get_connection() as conn:
            conn.executescript(SCHEMA_SQL)
            conn.commit()
