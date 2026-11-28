from b1evidence.config import Paths
from b1evidence.manifest.keys import list_keys, rotate_keypair
from b1evidence.manifest.service import create_manifest
from b1evidence.manifest.signing import read_envelope
from b1evidence.verify.verifier import manifest_path, verify_case


def test_rotation_keeps_old_manifest_valid(case):
    root, pub, _ = case
    keys = Paths(root).keys
    old = list_keys(keys)["active"]
    assert read_envelope(manifest_path(root, "C1"))["key_id"] == old
    new = rotate_keypair(keys)
    assert new != old and (keys / "retired" / f"{old}.key.pem").is_file()
    assert list_keys(keys) == {"active": new, "retired": [old], "public": sorted([old, new])}
    assert verify_case(root, "C1", "t", "r")["ok"]  # old manifest, old public key kept
    create_manifest(root, "C1", "t")
    env = read_envelope(manifest_path(root, "C1"))
    assert env["key_id"] == new
    assert verify_case(root, "C1", "t", "r")["ok"]
