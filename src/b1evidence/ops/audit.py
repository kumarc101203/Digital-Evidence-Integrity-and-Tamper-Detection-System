"""Scheduled audit: verify every (or the chosen) case and write a timestamped JSON report."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .. import __version__
from ..config import B1Error, Paths, check_id
from ..custody.ledger import utc_now
from ..verify.verifier import verify_case


def audit(root, cases, actor: str, record: bool = True, out=None) -> tuple[bool, dict, Path]:
    """Run verify_case for each case (None = every manifest in manifests/) and write reports/audit_<utc>.json.

    Returns (all_ok, report, report_path). A case that cannot be verified at all counts as a failure.
    """
    paths = Paths(root)
    if cases is None:
        cases = sorted(p.name.removesuffix(".manifest.json") for p in paths.manifests.glob("*.manifest.json"))
    if not cases:
        raise B1Error("no manifests to audit; sign a case first")
    entries = []
    for cid in cases:
        check_id(cid, "case_id")
        try:
            res = verify_case(root, cid, actor, "audit", record=record)
            entries.append({"case_id": cid, "ok": res["ok"], "signature": res["signature"], "chain": res["chain"],
                            "merkle": res["merkle"], "results": res["results"]})
        except (B1Error, OSError) as exc:
            entries.append({"case_id": cid, "ok": False, "error": str(exc)})
    ok = all(e["ok"] for e in entries)
    report = {"generated_utc": utc_now(), "tool_version": __version__, "actor": actor, "ok": ok, "cases": entries}
    out_dir = Path(out) if out else paths.reports
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"audit_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')}.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return ok, report, path
