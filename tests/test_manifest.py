import copy
import re
from pathlib import Path

import pytest

from b1evidence.config import B1Error
from b1evidence.manifest.canonical import canonical_bytes
from b1evidence.manifest.keys import generate_keypair, load_public
from b1evidence.manifest.signing import read_envelope, verify_envelope
from b1evidence.verify.verifier import manifest_path


def test_sign_verify_and_tamper(case):
    root, pub, _ = case
    env = read_envelope(manifest_path(root, "C1"))
    pk = load_public(pub)
    assert verify_envelope(env, pk) == (True, "ok")
    bad = copy.deepcopy(env)
    bad["manifest"]["evidence"][0]["byte_size"] += 1
    assert not verify_envelope(bad, pk)[0]
    bad = copy.deepcopy(env)
    bad["signature_b64"] = "A" * len(bad["signature_b64"])
    assert not verify_envelope(bad, pk)[0]
    assert not verify_envelope({"nonsense": 1}, pk)[0]


def test_wrong_key_fails(case, tmp_path):
    root, _, _ = case
    kid = generate_keypair(tmp_path / "other")
    env = read_envelope(manifest_path(root, "C1"))
    assert not verify_envelope(env, load_public(tmp_path / "other" / f"{kid}.pub.pem"))[0]


def test_canonical_order_independent():
    assert canonical_bytes({"b": 1, "a": [1, 2]}) == canonical_bytes({"a": [1, 2], "b": 1}) == b'{"a":[1,2],"b":1}'


def test_keygen_refuses_overwrite(tmp_path):
    generate_keypair(tmp_path)
    with pytest.raises(B1Error):
        generate_keypair(tmp_path)


def test_no_private_key_in_repo():
    repo = Path(__file__).resolve().parent.parent
    for d in ("src", "samples", "docs", "scripts", "tests"):
        for f in (repo / d).rglob("*"):
            if f.is_file() and f.suffix in {".py", ".pem", ".json", ".md"} and f != Path(__file__):
                assert "PRIVATE KEY" not in f.read_text(encoding="utf-8", errors="ignore"), f
