import hashlib

from b1evidence.ingest.hashing import stream_hash


def test_known_vectors(tmp_path):
    p = tmp_path / "a"
    p.write_bytes(b"abc")
    assert stream_hash(p) == (3, hashlib.sha256(b"abc").hexdigest(), hashlib.sha512(b"abc").hexdigest())
    assert stream_hash(p)[1].startswith("ba7816bf")


def test_empty(tmp_path):
    p = tmp_path / "e"
    p.write_bytes(b"")
    assert stream_hash(p)[:2] == (0, hashlib.sha256(b"").hexdigest())


def test_multi_chunk_and_boundary(tmp_path):
    for n in (1 << 20, (1 << 20) + 1, 3 * (1 << 20) + 17):
        p = tmp_path / f"f{n}"
        data = bytes(i % 251 for i in range(n))
        p.write_bytes(data)
        assert stream_hash(p) == (n, hashlib.sha256(data).hexdigest(), hashlib.sha512(data).hexdigest())
