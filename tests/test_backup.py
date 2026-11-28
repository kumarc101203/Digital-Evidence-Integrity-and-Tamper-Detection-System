import pytest

from b1evidence.config import B1Error, Paths
from b1evidence.custody.db import connect
from b1evidence.custody.ledger import chain_state
from b1evidence.ops.backup import backup, restore


def head(root):
    conn = connect(Paths(root).db)
    try:
        return chain_state(conn)
    finally:
        conn.close()


def test_backup_restore_roundtrip(case, tmp_path):
    root, _, _ = case
    dest, new = tmp_path / "bk", tmp_path / "restored"
    info = backup(root, dest)
    assert "custody.db" in info["files"] and any(k.startswith("manifests/") for k in info["files"])
    assert not list(dest.rglob("*.key.pem")) and not (dest / "evidence_original_readonly").exists()
    assert any(dest.rglob("*.pub.pem"))
    r = restore(new, dest)
    assert head(new) == head(root) and r["chain_head"] == head(root)[1]
    assert (new / "manifests" / "C1.manifest.json").is_file()


def test_restore_refuses_existing_db(case, tmp_path):
    root, _, _ = case
    backup(root, tmp_path / "bk")
    with pytest.raises(B1Error, match="already exists"):
        restore(root, tmp_path / "bk")


def test_restore_refuses_edited_file(case, tmp_path):
    root, _, _ = case
    dest = tmp_path / "bk"
    backup(root, dest)
    m = dest / "manifests" / "C1.manifest.json"
    m.write_bytes(m.read_bytes() + b" ")
    with pytest.raises(B1Error, match="altered"):
        restore(tmp_path / "new", dest)
    assert not (tmp_path / "new" / "custody.db").exists()


def test_backup_needs_empty_dest(case, tmp_path):
    root, _, _ = case
    (tmp_path / "bk").mkdir()
    (tmp_path / "bk" / "x").write_text("x")
    with pytest.raises(B1Error, match="not empty"):
        backup(root, tmp_path / "bk")
