import hashlib
import os

import pytest

from b1evidence.config import B1Error, Paths
from b1evidence.ingest.registry import list_evidence, make_working_copy, register
from b1evidence.custody.db import connect
from b1evidence.custody.ledger import list_events, validate_chain


def test_register(case):
    root, _, srcs = case
    p = Paths(root)
    rows = list_evidence(root, "C1")
    assert len(rows) == 3
    for r, s in zip(rows, srcs):
        data = s.read_bytes()
        assert r["sha256"] == hashlib.sha256(data).hexdigest() and r["sha512"] == hashlib.sha512(data).hexdigest()
        stored = p.originals / r["stored_name"]
        assert not os.access(stored, os.W_OK)
        assert stored.read_bytes() == data == s.read_bytes()
    conn = connect(p.db)
    assert [e["action"] for e in list_events(conn)][:3] == ["REGISTER"] * 3
    assert validate_chain(conn)[0]


def test_rejections(case, tmp_path):
    root, _, srcs = case
    with pytest.raises(B1Error):
        register(root, "C1", "E0", srcs[0], "t")  # duplicate
    for bad in ("../x", "a b", "", "x" * 65):
        with pytest.raises(B1Error):
            register(root, "C1", bad, srcs[0], "t")
    with pytest.raises(B1Error):
        register(root, "C1", "N1", tmp_path, "t")  # directory, not a file
    with pytest.raises(B1Error):
        register(root, "C1", "N2", srcs[0], "t", timezone="Mars/Base")


def test_working_copy_writable_and_logged(case):
    root, _, _ = case
    dest = make_working_copy(root, "E0", "tester")
    assert os.access(dest, os.W_OK)
    conn = connect(Paths(root).db)
    assert list_events(conn)[-1]["action"] == "WORKING_COPY"
