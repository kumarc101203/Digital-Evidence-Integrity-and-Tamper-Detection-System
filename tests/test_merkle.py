import hashlib
import pytest
from b1evidence.config import Paths
from b1evidence.custody.merkle import inclusion_proof, merkle_root, verify_proof
from b1evidence.manifest.keys import load_private
from b1evidence.manifest.signing import read_envelope, sign, write_envelope
from b1evidence.verify.verifier import manifest_path, verify_case


def hs(n):
    return [hashlib.sha256(bytes([i])).hexdigest() for i in range(n)]


def test_root_stable_and_empty():
    assert merkle_root(hs(5)) == merkle_root(hs(5)) != merkle_root(hs(6))
    assert merkle_root([]) == hashlib.sha256(b"").hexdigest()


@pytest.mark.parametrize("n", range(1, 10))
def test_all_proofs_verify(n):
    h = hs(n)
    root = merkle_root(h)
    for i in range(n):
        assert verify_proof(h[i], i, n, inclusion_proof(h, i), root)


def test_tampered_proof_fails():
    h = hs(7)
    root = merkle_root(h)
    proof = inclusion_proof(h, 3)
    assert not verify_proof(h[4], 3, 7, proof, root)
    assert not verify_proof(h[3], 3, 7, proof[:-1], root)
    assert not verify_proof(h[3], 2, 7, proof, root)
    assert not verify_proof(h[3], 3, 7, ["zz"] + proof[1:], root)


def test_manifest_carries_root_and_verifier_flags_swap(case):
    root, pub, _ = case
    p = manifest_path(root, "C1")
    env = read_envelope(p)
    m = env["manifest"]
    assert m["merkle_leaf_count"] == m["event_count"] and len(m["merkle_root"]) == 64
    assert verify_case(root, "C1", "t", "r", pub)["merkle"]["ok"]
    m["merkle_root"] = "0" * 64
    priv, _ = load_private(Paths(root).keys)
    write_envelope(sign(m, priv), p)  # validly signed, wrong root
    res = verify_case(root, "C1", "t", "r", pub)
    assert res["signature"]["status"] == "VALID" and not res["merkle"]["ok"] and not res["ok"]


def test_old_manifest_without_root_still_ok(case):
    root, pub, _ = case
    p = manifest_path(root, "C1")
    m = read_envelope(p)["manifest"]
    del m["merkle_root"], m["merkle_leaf_count"]
    priv, _ = load_private(Paths(root).keys)
    write_envelope(sign(m, priv), p)
    res = verify_case(root, "C1", "t", "r", pub)
    assert res["merkle"]["ok"] and res["ok"]
