import json
from b1evidence.cli import main
from b1evidence.config import Paths
from b1evidence.report.exporters import verify_file_signature
from b1evidence.manifest.keys import load_public
from b1evidence.verify.verifier import verify_case
from b1evidence.report.exporters import export_all


def test_signed_report_valid_then_edited_fails(case):
    root, pub, _ = case
    res = verify_case(root, "C1", "t", "r", pub)
    files = export_all(root, "C1", res, "json", "t", sign=True)
    rep = next(f for f in files if f.suffix == ".json")
    assert rep.with_name(rep.name + ".sig") in files
    assert verify_file_signature(rep, load_public(pub)) == (True, "ok")
    rep.write_text(rep.read_text(encoding="utf-8") + " ", encoding="utf-8")
    assert not verify_file_signature(rep, load_public(pub))[0]


def test_unsigned_by_default(case):
    root, pub, _ = case
    res = verify_case(root, "C1", "t", "r", pub)
    assert not any(f.suffix == ".sig" for f in export_all(root, "C1", res, "json", "t"))


def test_cli_new_commands(case, tmp_path, capsys):
    root, pub, _ = case
    b = ["--root", str(root)]
    assert main(b + ["verify", "--case", "C1", "--actor", "t", "--no-record"]) == 0
    assert main(b + ["merkle-proof", "--event-id", "1", "--case", "C1"]) == 0
    assert main(b + ["merkle-proof", "--event-id", "9999"]) == 2
    assert main(b + ["export", "--case", "C1", "--actor", "t", "--format", "json", "--sign"]) == 0
    rep = str(Paths(root).reports / "C1_report.json")
    assert main(b + ["verify-report", "--file", rep]) == 0
    (Paths(root).reports / "C1_report.json").write_text("{}", encoding="utf-8")
    assert main(b + ["verify-report", "--file", rep]) == 1
    assert main(b + ["rotate-key", "--actor", "t"]) == 0
    assert main(b + ["keys"]) == 0
    assert main(b + ["manifest", "--case", "C1", "--actor", "t"]) == 0
    assert main(b + ["verify", "--case", "C1", "--actor", "t"]) == 0
    assert main(b + ["verify-timestamp", "--case", "C1"]) == 2  # no token


def test_hash_command_progress_and_expect(tmp_path, capsys):
    import hashlib
    f = tmp_path / "big.bin"
    data = bytes(range(256)) * (5 * 4096)  # 5 MiB
    f.write_bytes(data)
    assert main(["hash", str(f), "--progress", "--expect-sha256", hashlib.sha256(data).hexdigest().upper()]) == 0
    cap = capsys.readouterr()
    assert hashlib.sha256(data).hexdigest() in cap.out and "\r" in cap.err
    assert main(["hash", str(f), "--expect-sha256", "0" * 64]) == 1


def test_stream_hash_progress_calls(tmp_path):
    from b1evidence.ingest.hashing import stream_hash
    f = tmp_path / "b.bin"
    f.write_bytes(b"x" * (5 << 20))
    calls = []
    stream_hash(f, progress=calls.append)
    assert len(calls) == 5 and calls[-1] == 5 << 20
