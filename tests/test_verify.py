import copy
import json
import shutil

import pytest

from b1evidence.config import B1Error, Paths
from b1evidence.manifest.signing import read_envelope, write_envelope
from b1evidence.tamper import scenarios as sc
from b1evidence.verify.verifier import manifest_path, verify_case


def snapshot(root):
    return {p.name: p.read_bytes() for p in Paths(root).originals.iterdir()}


def test_unchanged_is_match_and_files_untouched(case):
    root, pub, _ = case
    before = snapshot(root)
    res = verify_case(root, "C1", "t", "r", pub)
    assert res["ok"] and all(r["status"] == "MATCH" for r in res["results"])
    assert snapshot(root) == before


@pytest.mark.parametrize("name,status,detail", [
    ("flip_byte", "MISMATCH", "MODIFIED"), ("truncate", "MISMATCH", "TRUNCATED"),
    ("rename", "NOT FOUND", "RENAMED"), ("replace", "MISMATCH", "MODIFIED"), ("delete", "NOT FOUND", "MISSING")])
def test_five_tamper_scenarios(case, tmp_path, name, status, detail):
    root, pub, _ = case
    work = sc.make_disposable(root, tmp_path / "work")
    stored = "E1__src1.bin"
    sc.APPLY[name](work, stored)
    res = verify_case(work, "C1", "t", "r", pub)
    r = next(x for x in res["results"] if x["evidence_id"] == "E1")
    assert (r["status"], r["detail"]) == (status, detail)
    if name == "rename":
        assert r["renamed_to"] == "renamed_" + stored
    assert not res["ok"]
    others = [x for x in res["results"] if x["evidence_id"] != "E1"]
    assert all(x["status"] == "MATCH" for x in others)
    # pristine root is untouched
    assert verify_case(root, "C1", "t", "r", pub)["ok"]


def test_altered_manifest_signature_invalid(case):
    root, pub, _ = case
    p = manifest_path(root, "C1")
    env = read_envelope(p)
    env["manifest"]["evidence"][0]["sha256"] = "0" * 64
    write_envelope(env, p)
    res = verify_case(root, "C1", "t", "r", pub)
    assert res["signature"]["status"] == "INVALID" and not res["ok"]


def test_chain_break_reported(case):
    import sqlite3
    root, pub, _ = case
    raw = sqlite3.connect(Paths(root).db)
    raw.execute("DROP TRIGGER custody_event_no_update")
    raw.execute("UPDATE custody_event SET actor='mallory' WHERE event_id=1")
    raw.commit()
    raw.close()
    res = verify_case(root, "C1", "t", "r", pub)
    assert not res["chain"]["ok"] and res["chain"]["first_bad_event_id"] == 1 and not res["ok"]


def test_tamper_guard_refuses_real_root(case):
    root, _, _ = case
    with pytest.raises(B1Error):
        sc.flip_byte(root, "E0__src0.bin")
