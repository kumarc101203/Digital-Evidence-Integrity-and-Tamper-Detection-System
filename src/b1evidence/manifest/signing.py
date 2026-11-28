"""Signed manifest: canonical JSON body + Ed25519 signature."""
from __future__ import annotations

import base64
import json
from pathlib import Path

from cryptography.exceptions import InvalidSignature

from .. import __version__
from ..config import B1Error
from ..custody.ledger import chain_state, list_events, utc_now
from ..custody.merkle import merkle_root
from ..ingest.models import EVIDENCE_FIELDS
from .canonical import canonical_bytes
from .keys import key_id_of


def build_manifest(conn, case_id: str, key_id: str) -> dict:
    """Collect the case evidence rows and the current chain head into a manifest dict."""
    rows = conn.execute(
        f"SELECT {', '.join(EVIDENCE_FIELDS)} FROM evidence WHERE case_id = ? ORDER BY evidence_id", [case_id]
    ).fetchall()
    if not rows:
        raise B1Error(f"no evidence registered for case {case_id!r}")
    count, head = chain_state(conn)
    leaves = [e["event_hash"] for e in list_events(conn)[:count]]
    return {
        "case_id": case_id,
        "generated_utc": utc_now(),
        "tool_version": __version__,
        "key_id": key_id,
        "evidence": [dict(r) for r in rows],
        "chain_head": head,
        "event_count": count,
        "merkle_root": merkle_root(leaves),
        "merkle_leaf_count": len(leaves),
    }


def sign(manifest: dict, private_key) -> dict:
    """Wrap a manifest in an envelope with a base64 Ed25519 signature."""
    return {
        "manifest": manifest,
        "signature_b64": base64.b64encode(private_key.sign(canonical_bytes(manifest))).decode("ascii"),
        "key_id": manifest["key_id"],
        "algorithm": "Ed25519",
    }


def verify_envelope(envelope: dict, public_key) -> tuple[bool, str]:
    """Return (valid, reason). Never raises on malformed input."""
    try:
        manifest, sig = envelope["manifest"], base64.b64decode(envelope["signature_b64"], validate=True)
        if envelope.get("algorithm") != "Ed25519":
            return False, "unsupported algorithm"
        if manifest.get("key_id") != envelope.get("key_id") or key_id_of(public_key) != manifest.get("key_id"):
            return False, "key_id does not match the supplied public key"
        public_key.verify(sig, canonical_bytes(manifest))
        return True, "ok"
    except InvalidSignature:
        return False, "signature does not match manifest content"
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        return False, f"malformed envelope: {exc}"


def write_envelope(envelope: dict, path) -> None:
    """Write the envelope as indented, key-sorted JSON."""
    Path(path).write_text(json.dumps(envelope, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def read_envelope(path) -> dict:
    """Read an envelope from disk or raise B1Error."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise B1Error(f"cannot read manifest {path}: {exc}") from exc


def issue_manifest(root, case_id: str, actor: str) -> Path:
    """Append a MANIFEST_SIGN event, then build, sign and write manifests/<case_id>.manifest.json."""
    from ..config import Paths, check_id
    from ..custody.db import connect
    from ..custody.ledger import append_event
    from .keys import load_private
    check_id(case_id, "case_id")
    paths = Paths(root)
    priv, kid = load_private(paths.keys)
    conn = connect(paths.db)
    try:
        if not conn.execute("SELECT 1 FROM evidence WHERE case_id = ?", [case_id]).fetchone():
            raise B1Error(f"no evidence registered for case {case_id!r}")
        append_event(conn, case_id, actor, "MANIFEST_SIGN", f"key_id={kid}")
        env = sign(build_manifest(conn, case_id, kid), priv)
    finally:
        conn.close()
    paths.manifests.mkdir(parents=True, exist_ok=True)
    out = paths.manifests / f"{case_id}.manifest.json"
    write_envelope(env, out)
    return out
