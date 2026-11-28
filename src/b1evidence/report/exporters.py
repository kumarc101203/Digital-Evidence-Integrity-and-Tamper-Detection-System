"""CSV / JSON exports built from the DB, the signed manifest and a fresh verification result."""
from __future__ import annotations

import csv
import json

from .. import __version__
from ..config import Paths
from ..custody.db import connect
from ..custody.ledger import append_event, list_events, utc_now

LIMITATIONS = [
    "A matching hash proves the bytes equal the recorded digest, not authorship, lawful acquisition or truthfulness.",
    "Append-only is enforced by SQLite triggers and a hash chain; it is not immutable without OS access controls and backups.",
    "Hash chain and signature detect tampering after registration; they cannot prove the evidence was untouched before registration.",
    "Timestamps come from the local system clock and are not externally attested.",
    "Read-only attribute on originals is a safeguard that the file owner can clear.",
]

CSV_FIELDS = ["case_id", "evidence_id", "original_name", "stored_name", "byte_size", "media_type", "sha256",
              "sha512", "acquisition_utc", "timezone", "examiner", "source", "notes", "verify_status", "verify_detail"]


def build_report(root, case_id: str, verification: dict) -> dict:
    """Assemble the report dict from the database, manifest and a verification result."""
    paths = Paths(root)
    conn = connect(paths.db)
    try:
        evidence = [dict(r) for r in conn.execute("SELECT * FROM evidence WHERE case_id = ? ORDER BY evidence_id", [case_id])]
        events = list_events(conn)
    finally:
        conn.close()
    ids = {e["evidence_id"] for e in evidence}
    return {
        "case_id": case_id, "generated_utc": utc_now(), "tool_version": __version__,
        "signature": verification["signature"], "chain": verification["chain"],
        "evidence": evidence, "verification": verification["results"],
        "custody_events": [e for e in events if e["evidence_id"] in ids or e["evidence_id"] == case_id],  # incl. case-level events such as SIGN_MANIFEST
        "limitations": LIMITATIONS,
    }


def export_json(report: dict, path) -> None:
    """Write the report as JSON."""
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def export_csv(report: dict, path) -> None:
    """Write one CSV row per evidence item with its verification status."""
    by_id = {v["evidence_id"]: v for v in report["verification"]}
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        w.writeheader()
        for e in report["evidence"]:
            v = by_id.get(e["evidence_id"], {})
            row = {k: e.get(k, "") for k in CSV_FIELDS}
            row.update(verify_status=v.get("status", ""), verify_detail=v.get("detail", ""))
            w.writerow(row)


def export_all(root, case_id: str, verification: dict, fmt: str, actor: str) -> list:
    """Write the requested formats, log an EXPORT event and return the paths."""
    from .pdf import export_pdf
    paths = Paths(root)
    paths.reports.mkdir(parents=True, exist_ok=True)
    report = build_report(root, case_id, verification)
    fmts = ["csv", "json", "pdf"] if fmt == "all" else [fmt]
    out = []
    for f in fmts:
        p = paths.reports / f"{case_id}_report.{f}"
        {"csv": export_csv, "json": export_json, "pdf": export_pdf}[f](report, p)
        out.append(p)
    conn = connect(paths.db)
    try:
        append_event(conn, case_id, actor, "EXPORT", "exported " + ",".join(p.name for p in out))
    finally:
        conn.close()
    return out
