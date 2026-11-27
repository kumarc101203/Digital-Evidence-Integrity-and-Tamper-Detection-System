"""Register evidence, create working copies. The source file is never modified."""
from __future__ import annotations

import mimetypes
import os
import shutil
import stat
from pathlib import Path

from ..config import B1Error, Paths, check_id, check_timezone
from ..custody.db import connect
from ..custody.ledger import append_event, utc_now
from .hashing import stream_hash
from .models import EVIDENCE_FIELDS, Evidence


def _force_remove(p: Path) -> None:
    try:
        os.chmod(p, stat.S_IWRITE)
        p.unlink()
    except OSError:
        pass


def register(root, case_id, evidence_id, source_path, examiner, source="", timezone="UTC", notes="") -> Evidence:
    """Hash, copy read-only, insert the evidence row and append a REGISTER event."""
    check_id(case_id, "case_id")
    check_id(evidence_id, "evidence_id")
    check_timezone(timezone)
    if not examiner or not str(examiner).strip():
        raise B1Error("examiner is required")
    src = Path(source_path)
    if not src.is_file():
        raise B1Error(f"source is not a regular file: {src}")
    paths = Paths(root)
    paths.ensure()
    conn = connect(paths.db)
    try:
        if conn.execute("SELECT 1 FROM evidence WHERE evidence_id = ?", [evidence_id]).fetchone():
            raise B1Error(f"evidence_id already registered: {evidence_id}")
        stored_name = f"{evidence_id}__{src.name}"
        dest = paths.originals / stored_name
        if dest.exists():
            raise B1Error(f"stored file already exists: {stored_name}")
        size, sha256, sha512 = stream_hash(src)
        shutil.copyfile(src, dest)
        c_size, c256, c512 = stream_hash(dest)
        if (c_size, c256, c512) != (size, sha256, sha512):
            _force_remove(dest)
            raise B1Error("copy hash differs from source hash; registration aborted")
        os.chmod(dest, stat.S_IREAD)  # Windows read-only attribute (same as attrib +R); POSIX 0o400
        ev = Evidence(case_id, evidence_id, source or "unspecified", examiner, utc_now(), timezone,
                      src.name, stored_name, size, mimetypes.guess_type(src.name)[0] or "application/octet-stream",
                      sha256, sha512, notes)
        conn.execute(f"INSERT INTO evidence ({', '.join(EVIDENCE_FIELDS)}) VALUES ({', '.join('?' * len(EVIDENCE_FIELDS))})",
                     [getattr(ev, f) for f in EVIDENCE_FIELDS])
        append_event(conn, evidence_id, examiner, "REGISTER", f"sha256={sha256} size={size}")
        return ev
    finally:
        conn.close()


def get_evidence(conn, evidence_id: str) -> dict:
    """Return one evidence row as a dict or raise B1Error."""
    row = conn.execute("SELECT * FROM evidence WHERE evidence_id = ?", [evidence_id]).fetchone()
    if not row:
        raise B1Error(f"unknown evidence_id: {evidence_id}")
    return dict(row)


def list_evidence(root, case_id: str | None = None) -> list[dict]:
    """Return evidence rows, optionally for one case."""
    paths = Paths(root)
    if not paths.db.exists():
        return []
    conn = connect(paths.db)
    try:
        q, a = ("SELECT * FROM evidence WHERE case_id = ? ORDER BY evidence_id", [case_id]) if case_id else \
               ("SELECT * FROM evidence ORDER BY case_id, evidence_id", [])
        return [dict(r) for r in conn.execute(q, a)]
    finally:
        conn.close()


def make_working_copy(root, evidence_id: str, actor: str) -> Path:
    """Copy an original to working_copies/ as writable and log WORKING_COPY."""
    check_id(evidence_id, "evidence_id")
    paths = Paths(root)
    conn = connect(paths.db)
    try:
        ev = get_evidence(conn, evidence_id)
        src = paths.originals / ev["stored_name"]
        if not src.is_file():
            raise B1Error("original evidence file is missing; cannot copy")
        dest = paths.working / ev["stored_name"]
        if dest.exists():
            raise B1Error(f"working copy already exists: {dest.name}")
        paths.working.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        os.chmod(dest, stat.S_IREAD | stat.S_IWRITE)
        _, h256, _ = stream_hash(dest)
        append_event(conn, evidence_id, actor, "WORKING_COPY",
                     f"copy sha256={h256} {'matches' if h256 == ev['sha256'] else 'DIFFERS FROM'} registered hash")
        return dest
    finally:
        conn.close()
