import csv
import json

from b1evidence.config import Paths
from b1evidence.report.exporters import export_all
from b1evidence.verify.verifier import verify_case


def test_exports(case):
    root, pub, _ = case
    res = verify_case(root, "C1", "t", "r", pub)
    files = {p.suffix: p for p in export_all(root, "C1", res, "all", "t")}
    rows = list(csv.DictReader(open(files[".csv"], encoding="utf-8")))
    assert {r["evidence_id"] for r in rows} == {"E0", "E1", "E2"} and all(r["verify_status"] == "MATCH" for r in rows)
    rep = json.loads(files[".json"].read_text(encoding="utf-8"))
    assert rep["tool_version"] and rep["limitations"] and {e["evidence_id"] for e in rep["evidence"]} == {"E0", "E1", "E2"}
    assert all(e["sha256"] in files[".csv"].read_text() for e in rep["evidence"])
    assert files[".pdf"].read_bytes().startswith(b"%PDF")
