"""Hash-chained custody ledger."""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from ..config import ZERO_HASH
from ..manifest.canonical import canonical_bytes

_HASHED = ("event_id", "evidence_id", "actor", "action", "timestamp_utc", "reason", "previous_event_hash")


def utc_now() -> str:
    """Current UTC time as an ISO 8601 string with microseconds and a Z suffix."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def compute_event_hash(event) -> str:
    """SHA-256 over the hashed fields of an event, including previous_event_hash."""
    return hashlib.sha256(canonical_bytes({k: event[k] for k in _HASHED})).hexdigest()


def append_event(conn, evidence_id: str, actor: str, action: str, reason: str, timestamp_utc: str | None = None) -> dict:
    """Append one event whose hash covers the previous event's hash."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        row = conn.execute("SELECT event_id, event_hash FROM custody_event ORDER BY event_id DESC LIMIT 1").fetchone()
        ev = {
            "event_id": (row["event_id"] + 1) if row else 1,
            "evidence_id": evidence_id,
            "actor": actor,
            "action": action,
            "timestamp_utc": timestamp_utc or utc_now(),
            "reason": reason,
            "previous_event_hash": row["event_hash"] if row else ZERO_HASH,
        }
        ev["event_hash"] = compute_event_hash(ev)
        conn.execute(
            "INSERT INTO custody_event (event_id, evidence_id, actor, action, timestamp_utc, reason,"
            " previous_event_hash, event_hash) VALUES (?,?,?,?,?,?,?,?)",
            [ev[k] for k in (*_HASHED, "event_hash")],
        )
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    return ev


def list_events(conn) -> list[dict]:
    """Return all custody events ordered by event_id."""
    return [dict(r) for r in conn.execute("SELECT * FROM custody_event ORDER BY event_id")]


def chain_state(conn) -> tuple[int, str]:
    """(event_count, head_hash) of the chain; (0, ZERO_HASH) when empty."""
    ev = list_events(conn)
    return (len(ev), ev[-1]["event_hash"]) if ev else (0, ZERO_HASH)


def validate_chain(conn, expected_head: tuple[int, str] | None = None) -> tuple[bool, int | None, str]:
    """Return (ok, first_bad_event_id, reason).

    expected_head = (event_count, head_hash), e.g. from a signed manifest; detects tail truncation.
    """
    prev, n = ZERO_HASH, 0
    events = list_events(conn)
    for ev in events:
        n += 1
        if ev["event_id"] != n:
            return False, ev["event_id"], f"event_id gap or reorder: expected {n}"
        if ev["previous_event_hash"] != prev:
            return False, ev["event_id"], "previous_event_hash does not match preceding event"
        if compute_event_hash(ev) != ev["event_hash"]:
            return False, ev["event_id"], "event_hash does not match event content"
        prev = ev["event_hash"]
    if expected_head is not None:
        count, head = expected_head
        if len(events) < count:
            return False, len(events) + 1, f"chain shorter than signed manifest ({len(events)} < {count})"
        if count and events[count - 1]["event_hash"] != head:
            return False, count, "event at manifest chain position differs from signed chain_head"
    return True, None, "ok"
