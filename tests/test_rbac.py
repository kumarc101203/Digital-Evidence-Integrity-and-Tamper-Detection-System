import json

import pytest

from b1evidence import rbac
from b1evidence.cli import main
from b1evidence.config import B1Error


def run(root, *a):
    return main(["--root", str(root), *a])


def test_off_by_default(case):
    root, _, _ = case
    assert not rbac.enabled(root)
    rbac.require(root, "anyone", "rotate-key")  # no-op
    assert run(root, "verify", "--case", "C1", "--actor", "nobody") == 0


def test_roles(case, tmp_path, capsys, monkeypatch):
    root, _, _ = case
    assert run(root, "user", "add", "--name", "bob", "--role", "reviewer") == 2  # first user must be admin
    assert not rbac.enabled(root)
    assert run(root, "user", "add", "--name", "root1", "--role", "admin") == 0
    monkeypatch.setenv("B1_ACTOR", "root1")
    assert run(root, "user", "add", "--name", "bob", "--role", "reviewer", "--token", "s3cret") == 0
    assert run(root, "user", "add", "--name", "eve", "--role", "examiner") == 0
    assert "s3cret" not in (root / "users.json").read_text() and "token_sha256" in (root / "users.json").read_text()
    # reviewer: read-only, cannot register or sign
    f = tmp_path / "x.bin"
    f.write_bytes(b"x")
    assert run(root, "register", "--case", "C1", "--id", "X", "--file", str(f), "--examiner", "bob") == 2
    assert run(root, "manifest", "--case", "C1", "--actor", "bob") == 2
    assert run(root, "verify", "--case", "C1", "--actor", "bob") == 0
    assert run(root, "audit", "--case", "C1", "--actor", "bob") == 0
    # examiner: can register and sign, cannot rotate keys or back up
    assert run(root, "register", "--case", "C1", "--id", "X", "--file", str(f), "--examiner", "eve") == 0
    assert run(root, "manifest", "--case", "C1", "--actor", "eve") == 0
    assert run(root, "rotate-key", "--actor", "eve") == 2
    # unknown actor denied, admin allowed
    assert run(root, "verify", "--case", "C1", "--actor", "mallory") == 2
    assert run(root, "rotate-key", "--actor", "root1") == 0
    assert run(root, "user", "list") == 0
    assert "bob" in capsys.readouterr().out


def test_examiner_backup_denied(case, tmp_path, monkeypatch):
    root, _, _ = case
    rbac.add_user(root, "a", "admin")
    rbac.add_user(root, "e", "examiner")
    monkeypatch.setenv("B1_ACTOR", "e")
    assert run(root, "backup", "--dest", str(tmp_path / "bk")) == 2
    assert not (tmp_path / "bk").exists()
    monkeypatch.setenv("B1_ACTOR", "a")
    assert run(root, "backup", "--dest", str(tmp_path / "bk")) == 0


def test_last_admin_and_bad_file(case):
    root, _, _ = case
    rbac.add_user(root, "a", "admin")
    with pytest.raises(B1Error):
        rbac.remove_user(root, "a")
    with pytest.raises(B1Error):
        rbac.add_user(root, "a", "reviewer")
    (root / "users.json").write_text("{not json")
    with pytest.raises(B1Error):  # damaged file fails closed instead of switching RBAC off
        rbac.require(root, "a", "list")
    (root / "users.json").write_text(json.dumps({"a": {"role": "root"}}))
    with pytest.raises(B1Error):
        rbac.load_users(root)
