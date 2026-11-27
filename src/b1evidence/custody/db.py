"""SQLite schema. custody_event is append-only: triggers abort UPDATE and DELETE."""
from __future__ import annotations

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS evidence (
    case_id TEXT NOT NULL,
    evidence_id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    examiner TEXT NOT NULL,
    acquisition_utc TEXT NOT NULL,
    timezone TEXT NOT NULL,
    original_name TEXT NOT NULL,
    stored_name TEXT NOT NULL UNIQUE,
    byte_size INTEGER NOT NULL,
    media_type TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    sha512 TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS custody_event (
    event_id INTEGER PRIMARY KEY,
    evidence_id TEXT NOT NULL,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    timestamp_utc TEXT NOT NULL,
    reason TEXT NOT NULL,
    previous_event_hash TEXT NOT NULL,
    event_hash TEXT NOT NULL UNIQUE
);
CREATE TRIGGER IF NOT EXISTS custody_event_no_update
BEFORE UPDATE ON custody_event
BEGIN SELECT RAISE(ABORT, 'custody_event is append-only: UPDATE blocked'); END;
CREATE TRIGGER IF NOT EXISTS custody_event_no_delete
BEFORE DELETE ON custody_event
BEGIN SELECT RAISE(ABORT, 'custody_event is append-only: DELETE blocked'); END;
"""


def connect(db_path) -> sqlite3.Connection:
    """Open the SQLite database, creating the schema and triggers if needed."""
    conn = sqlite3.connect(str(db_path), isolation_level=None)  # explicit transactions
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
