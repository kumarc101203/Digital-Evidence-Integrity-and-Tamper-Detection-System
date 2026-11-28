"""Verification against the signed manifest. Reports only; never modifies or repairs evidence."""
from __future__ import annotations

from pathlib import Path

from ..config import B1Error, Paths
from ..custody.db import connect
from ..custody.ledger import append_event, list_events, validate_chain
from ..custody.merkle import merkle_root
from ..ingest.hashing import stream_hash
from ..manifest.keys import load_public
from ..manifest.signing import read_envelope, verify_envelope

MATCH, MISMATCH, NOT_FOUND = "MATCH", "MISMATCH", "NOT FOUND"


def manifest_path(root, case_id: str) -> Path:
    """Path of the signed manifest for a case."""
    return Paths(root).manifests / f"{case_id}.manifest.json"


def _classify(directory: Path, ev: dict, known_names: set[str]) -> dict:
    res = {"evidence_id": ev["evidence_id"], "stored_name": ev["stored_name"],
           "expected_sha256": ev["sha256"], "expected_size": ev["byte_size"],
           "actual_sha256": None, "actual_size": None, "renamed_to": None}
    f = directory / ev["stored_name"]
    if f.is_file():
        size, h256, h512 = stream_hash(f)
        res.update(actual_sha256=h256, actual_size=size)
        if h256 == ev["sha256"] and h512 == ev["sha512"] and size == ev["byte_size"]:
            res.update(status=MATCH, detail="UNCHANGED")
        else:
            res.update(status=MISMATCH, detail="TRUNCATED" if size < ev["byte_size"] else "MODIFIED")
        return res
    # Not found by name: look for a file with the recorded hash under another name.
    if directory.is_dir():
        for other in sorted(directory.iterdir()):
            if other.name in known_names or not other.is_file() or other.stat().st_size != ev["byte_size"]:
                continue
            if stream_hash(other)[1] == ev["sha256"]:
                res.update(status=NOT_FOUND, detail="RENAMED", renamed_to=other.name)
                return res
    res.update(status=NOT_FOUND, detail="MISSING")
    return res


def verify_case(root, case_id: str, actor: str, reason: str = "scheduled verification",
                public_key_path=None, evidence_ids=None, record: bool = True) -> dict:
    """Check signature, chain and every file; optionally log VERIFY events. Never modifies evidence."""
    paths = Paths(root)
    envelope = read_envelope(manifest_path(root, case_id))
    key_id = envelope.get("key_id", "")
    pub_path = Path(public_key_path) if public_key_path else paths.keys / f"{key_id}.pub.pem"
    if not key_id.isalnum() and not public_key_path:
        raise B1Error("manifest has no valid key_id")
    ok, sig_reason = verify_envelope(envelope, load_public(pub_path))
    manifest = envelope.get("manifest", {}) if isinstance(envelope.get("manifest"), dict) else {}
    evidence = manifest.get("evidence", [])
    known = {e["stored_name"] for e in evidence}
    results = [_classify(paths.originals, e, known) for e in evidence
               if evidence_ids is None or e["evidence_id"] in evidence_ids]
    conn = connect(paths.db)
    try:
        chain_ok, bad_id, chain_reason = validate_chain(
            conn, (manifest.get("event_count", 0), manifest.get("chain_head")) if manifest else None)
        if "merkle_root" in manifest:
            n = manifest.get("merkle_leaf_count", manifest.get("event_count", 0))
            got = merkle_root([e["event_hash"] for e in list_events(conn)[:n]])
            merkle_ok = got == manifest["merkle_root"] and n == manifest.get("event_count")
            merkle = {"ok": merkle_ok, "reason": "ok" if merkle_ok else "Merkle root differs from signed manifest"}
        else:
            merkle = {"ok": True, "reason": "manifest has no merkle_root (older manifest)"}
        if record:
            for r in results:
                append_event(conn, r["evidence_id"], actor, "VERIFY",
                             f"{r['status']}/{r['detail']}: {reason}")
    finally:
        conn.close()
    return {
        "case_id": case_id,
        "signature": {"status": "VALID" if ok else "INVALID", "key_id": key_id, "reason": sig_reason},
        "chain": {"ok": chain_ok, "first_bad_event_id": bad_id, "reason": chain_reason},
        "merkle": merkle,
        "results": results,
        "all_match": bool(results) and all(r["status"] == MATCH for r in results),
        "ok": ok and chain_ok and merkle["ok"] and bool(results) and all(r["status"] == MATCH for r in results),
    }
