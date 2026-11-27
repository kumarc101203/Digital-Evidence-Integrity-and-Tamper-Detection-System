"""Build, sign and store a case manifest."""
from __future__ import annotations

from ..config import Paths, check_id
from ..custody.db import connect
from ..custody.ledger import append_event
from .keys import load_private
from .signing import build_manifest, sign, write_envelope


def create_manifest(root, case_id: str, actor: str, key_id: str | None = None):
    """Build, sign and write the case manifest, then append SIGN_MANIFEST."""
    from ..verify.verifier import manifest_path
    check_id(case_id, "case_id")
    paths = Paths(root)
    priv, kid = load_private(paths.keys, key_id)
    conn = connect(paths.db)
    try:
        # head is captured before the SIGN_MANIFEST event, so the manifest covers all prior events
        manifest = build_manifest(conn, case_id, kid)
        env = sign(manifest, priv)
        append_event(conn, case_id, actor, "SIGN_MANIFEST", f"key_id={kid} events={manifest['event_count']}")
    finally:
        conn.close()
    paths.manifests.mkdir(parents=True, exist_ok=True)
    out = manifest_path(root, case_id)
    write_envelope(env, out)
    return out, env
