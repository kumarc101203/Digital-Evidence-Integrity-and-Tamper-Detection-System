import json

from b1evidence.cli import main
from b1evidence.config import Paths


def test_audit_pass_then_fail(case, capsys):
    root, _, _ = case
    base = ["--root", str(root), "audit", "--all", "--actor", "cron"]
    assert main(base) == 0
    reports = sorted(Paths(root).reports.glob("audit_*.json"))
    assert len(reports) == 1 and json.loads(reports[0].read_text())["ok"] is True
    f = next(Paths(root).originals.iterdir())
    f.chmod(0o666)
    f.write_bytes(b"X" + f.read_bytes()[1:])
    assert main(base) == 1
    reports = sorted(Paths(root).reports.glob("audit_*.json"))
    assert len(reports) == 2 and json.loads(reports[-1].read_text())["ok"] is False
    assert "FAIL" in capsys.readouterr().out


def test_audit_no_manifest_and_no_record(case, tmp_path):
    root, _, _ = case
    assert main(["--root", str(root), "audit", "--case", "NOPE", "--actor", "a"]) == 1  # unreadable manifest = failure
    assert main(["--root", str(tmp_path / "empty"), "audit", "--actor", "a"]) == 2
    assert main(["--root", str(root), "audit", "--actor", "a", "--no-record", "--out", str(tmp_path / "o")]) == 0
    assert len(list((tmp_path / "o").glob("audit_*.json"))) == 1
