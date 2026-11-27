"""Tamper scenarios. They only run inside a disposable copy of a case root (marked by a guard file)."""
from __future__ import annotations

import os
import shutil
import stat
from pathlib import Path

from ..config import B1Error, Paths

MARKER = ".b1_disposable"
SCENARIOS = ("flip_byte", "truncate", "rename", "replace", "delete")
EXPECTED_DETAIL = {"flip_byte": "MODIFIED", "truncate": "TRUNCATED", "rename": "RENAMED",
                   "replace": "MODIFIED", "delete": "MISSING"}


def make_disposable(root, dest) -> Path:
    """Copy a case root (without private keys) to dest and mark it disposable."""
    dest = Path(dest)
    shutil.copytree(root, dest, ignore=shutil.ignore_patterns("*.key.pem", MARKER))
    for p in Paths(dest).originals.glob("*"):
        os.chmod(p, stat.S_IREAD | stat.S_IWRITE)
    (dest / MARKER).write_text("disposable copy created by b1evidence tamper tests\n", encoding="utf-8")
    return dest


def restore(disposable_root, pristine_root, stored_name: str) -> None:
    """Put one original file back from the pristine root (used between validation runs)."""
    _guard(disposable_root)
    d = Paths(disposable_root).originals
    for p in d.glob("*"):
        if p.name != stored_name and not (Paths(pristine_root).originals / p.name).exists():
            p.unlink()  # remove renamed file
    shutil.copyfile(Paths(pristine_root).originals / stored_name, d / stored_name)


def _guard(root) -> Path:
    if not (Path(root) / MARKER).is_file():
        raise B1Error("refusing to tamper: not a disposable copy (use make_disposable first)")
    return Paths(root).originals


def _target(root, stored_name: str) -> Path:
    p = _guard(root) / stored_name
    if not p.is_file():
        raise B1Error(f"no such evidence file in disposable copy: {stored_name}")
    return p


def flip_byte(root, stored_name: str) -> str:
    """Flip the lowest bit of the middle byte; returns a description."""
    p = _target(root, stored_name)
    data = bytearray(p.read_bytes())
    if not data:
        raise B1Error("cannot flip a byte in an empty file")
    i = len(data) // 2
    data[i] ^= 0x01
    p.write_bytes(bytes(data))
    return f"flipped lowest bit of byte {i}"


def truncate(root, stored_name: str) -> str:
    """Truncate the file to half its length; returns a description."""
    p = _target(root, stored_name)
    n = p.stat().st_size // 2
    with open(p, "r+b") as f:
        f.truncate(n)
    return f"truncated to {n} bytes"


def rename(root, stored_name: str) -> str:
    """Rename the file; returns a description."""
    p = _target(root, stored_name)
    new = p.with_name("renamed_" + p.name)
    p.rename(new)
    return f"renamed to {new.name}"


def replace(root, stored_name: str) -> str:
    """Overwrite with inverted content of the same size; returns a description."""
    p = _target(root, stored_name)
    data = p.read_bytes()
    if not data:
        raise B1Error("cannot replace an empty file")
    p.write_bytes(bytes(b ^ 0xFF for b in data))
    return "replaced with different content of the same size"


def delete(root, stored_name: str) -> str:
    """Delete the file; returns a description."""
    _target(root, stored_name).unlink()
    return "deleted"


APPLY = {"flip_byte": flip_byte, "truncate": truncate, "rename": rename, "replace": replace, "delete": delete}


def run_demo(root, case_id: str, actor: str) -> list[dict]:
    """Apply every scenario to the first evidence file of a case in a temp disposable copy and verify each.

    Returns one dict per scenario: scenario, action, status, detail, expected, detected. Nothing in root changes.
    """
    import tempfile
    from ..ingest import registry
    from ..manifest.signing import read_envelope
    from ..verify.verifier import manifest_path, verify_case
    ev = registry.list_evidence(root, case_id)
    if not ev:
        raise B1Error("no evidence for this case")
    target = ev[0]["stored_name"]
    pub = Paths(root).keys / f"{read_envelope(manifest_path(root, case_id))['key_id']}.pub.pem"
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        work = make_disposable(root, Path(tmp) / "case")
        for name in SCENARIOS:
            note = APPLY[name](work, target)
            res = verify_case(work, case_id, actor, f"tamper-demo {name}", public_key_path=pub, record=False)
            r = [x for x in res["results"] if x["stored_name"] == target][0]
            rows.append({"scenario": name, "action": note, "status": r["status"], "detail": r["detail"],
                         "expected": EXPECTED_DETAIL[name],
                         "detected": r["status"] != "MATCH" and r["detail"] == EXPECTED_DETAIL[name]})
            restore(work, root, target)
    return rows
