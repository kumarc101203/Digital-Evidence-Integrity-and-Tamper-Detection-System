import json

from b1evidence.cli import main


def test_cli_end_to_end(tmp_path, capsys, monkeypatch):
    root = str(tmp_path / "w")
    f = tmp_path / "x.txt"
    f.write_bytes(b"evidence")
    base = ["--root", root]
    assert main(base + ["init"]) == 0
    assert main(base + ["keygen"]) == 0
    assert main(base + ["register", "--case", "K", "--id", "E1", "--file", str(f), "--examiner", "me"]) == 0
    assert main(base + ["list", "--case", "K"]) == 0
    assert "E1" in capsys.readouterr().out
    assert main(base + ["manifest", "--case", "K", "--actor", "me"]) == 0
    assert main(base + ["verify", "--case", "K", "--actor", "me"]) == 0
    assert main(base + ["chain-check", "--case", "K"]) == 0
    assert main(base + ["export", "--case", "K", "--actor", "me", "--format", "csv"]) == 0
    assert main(base + ["tamper-demo", "--case", "K", "--actor", "me"]) == 0
    out = capsys.readouterr().out
    assert out.count("(detected)") == 5
    assert main(base + ["verify", "--case", "K", "--actor", "me"]) == 0  # real root unharmed


def test_cli_errors(tmp_path, capsys):
    assert main(["--root", str(tmp_path), "register", "--case", "../x", "--id", "E", "--file", "nope", "--examiner", "m"]) == 2
