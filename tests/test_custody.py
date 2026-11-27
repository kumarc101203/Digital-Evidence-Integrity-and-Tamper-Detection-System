import sqlite3

import pytest

from b1evidence.custody.db import connect
from b1evidence.custody.ledger import append_event, chain_state, validate_chain


def make(tmp_path, n=4):
    conn = connect(tmp_path / "c.db")
    for i in range(n):
        append_event(conn, "E", "a", "ACT", f"r{i}")
    return conn


def test_update_delete_blocked(tmp_path):
    conn = make(tmp_path)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("UPDATE custody_event SET reason='x' WHERE event_id=1")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("DELETE FROM custody_event WHERE event_id=1")
    assert validate_chain(conn)[0]


def test_altered_event_detected(tmp_path):
    conn = make(tmp_path)
    conn.execute("DROP TRIGGER custody_event_no_update")
    conn.execute("UPDATE custody_event SET reason='edited' WHERE event_id=2")
    ok, bad, _ = validate_chain(conn)
    assert (ok, bad) == (False, 2)


def test_deleted_middle_and_tail(tmp_path):
    conn = make(tmp_path)
    head = chain_state(conn)
    conn.execute("DROP TRIGGER custody_event_no_delete")
    conn.execute("DELETE FROM custody_event WHERE event_id=4")
    assert validate_chain(conn)[0]  # internally consistent...
    assert not validate_chain(conn, head)[0]  # ...but shorter than the signed head
    conn.execute("DELETE FROM custody_event WHERE event_id=2")
    assert not validate_chain(conn)[0]


def test_wrong_previous_hash(tmp_path):
    conn = make(tmp_path)
    conn.execute("DROP TRIGGER custody_event_no_update")
    conn.execute("UPDATE custody_event SET previous_event_hash=? WHERE event_id=3", ["f" * 64])
    assert validate_chain(conn)[1] == 3
