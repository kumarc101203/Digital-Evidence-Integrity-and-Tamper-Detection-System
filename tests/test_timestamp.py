import hashlib
from b1evidence.custody.ledger import list_events
from b1evidence.custody.db import connect
from b1evidence.config import Paths
from b1evidence.manifest.service import create_manifest
from b1evidence.manifest.signing import read_envelope
from b1evidence.manifest.timestamp import MockProvider, build_request, manifest_digest, verify_timestamp


def test_mock_round_trip_and_wrong_digest():
    d = hashlib.sha256(b"x").digest()
    tok = MockProvider().stamp(d)
    assert verify_timestamp(tok, d)[0]
    assert not verify_timestamp(tok, hashlib.sha256(b"y").digest())[0]
    assert not verify_timestamp(b"garbage", d)[0]


def test_request_der():
    req = build_request(hashlib.sha256(b"x").digest(), nonce=255)
    assert req[0] == 0x30 and req[1] == len(req) - 2


def test_create_manifest_with_timestamper(case):
    root, _, _ = case
    out, env = create_manifest(root, "C1", "t", timestamper=MockProvider())
    tsr = out.with_suffix(".tsr")
    assert verify_timestamp(tsr.read_bytes(), manifest_digest(read_envelope(out)["manifest"]))[0]
    conn = connect(Paths(root).db)
    try:
        assert list_events(conn)[-1]["action"] == "TIMESTAMP"
    finally:
        conn.close()
