"""Backup and restore of the custody database, manifests and public keys. Private keys and originals are never copied."""
from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
from pathlib import Path

from ..config import B1Error, Paths
from ..custody.db import connect
from ..custody.ledger import chain_state, utc_now, validate_chain

MANIFEST_NAME = "backup_manifest.json"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def backup(root, dest) -> dict:
    """Copy custody.db (SQLite online backup), manifests/, keys/*.pub.pem and key_id.txt into an empty dest.

    Writes backup_manifest.json with the SHA-256 of every file and returns it.
    """
    paths, dest = Paths(root), Path(dest)
    if not paths.db.is_file():
        raise B1Error(f"no custody database under {paths.root}")
    if dest.exists() and any(dest.iterdir()):
        raise B1Error(f"backup destination is not empty: {dest}")
    dest.mkdir(parents=True, exist_ok=True)
    src, dst = sqlite3.connect(str(paths.db)), sqlite3.connect(str(dest / "custody.db"))
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    copies = [(p, Path("manifests") / p.name) for p in sorted(paths.manifests.glob("*")) if p.is_file()]
    copies += [(p, Path("keys") / p.name) for p in sorted(paths.keys.glob("*.pub.pem"))]
    if (paths.keys / "key_id.txt").is_file():
        copies.append((paths.keys / "key_id.txt", Path("keys") / "key_id.txt"))
    for p, rel in copies:
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest / rel)
    files = {"custody.db": _sha(dest / "custody.db")}
    files.update({rel.as_posix(): _sha(dest / rel) for _, rel in copies})
    info = {"created_utc": utc_now(), "files": files,
            "note": "originals are not included; back them up separately at OS level"}
    (dest / MANIFEST_NAME).write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    return info


def restore(root, src) -> dict:
    """Restore a backup into a root that has no custody.db. Checks every SHA-256, then validates the chain.

    Returns {"event_count", "chain_head", "files"}. On a failed chain check the restored database is removed.
    """
    paths, src = Paths(root), Path(src)
    if paths.db.exists():
        raise B1Error(f"refusing to restore: {paths.db} already exists")
    try:
        files = json.loads((src / MANIFEST_NAME).read_text(encoding="utf-8"))["files"]
        assert isinstance(files, dict) and "custody.db" in files
    except (OSError, ValueError, KeyError, AssertionError) as exc:
        raise B1Error(f"not a valid backup directory: {src}") from exc
    base = src.resolve()
    for rel, digest in files.items():
        f = (src / rel).resolve()
        if base not in f.parents or not f.is_file():
            raise B1Error(f"backup file missing or outside the backup: {rel}")
        if _sha(f) != digest:
            raise B1Error(f"backup file altered (SHA-256 mismatch): {rel}")
    paths.ensure()
    for rel in files:
        target = paths.root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / rel, target)
    conn = connect(paths.db)
    try:
        ok, bad, why = validate_chain(conn)
        head = chain_state(conn)
    finally:
        conn.close()
    if not ok:
        paths.db.unlink()
        raise B1Error(f"restored chain is invalid at event {bad}: {why}; database removed")
    return {"event_count": head[0], "chain_head": head[1], "files": len(files)}
