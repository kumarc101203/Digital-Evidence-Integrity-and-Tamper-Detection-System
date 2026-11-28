"""Smoke tests for the optional Streamlit UI (skipped when streamlit is not installed)."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = Path(__file__).resolve().parent.parent / "src" / "b1evidence" / "ui" / "app.py"


def test_import():
    import b1evidence.ui.app as app
    assert "Verify" in app.PAGES and set(app.PAGES) == set(app.PAGE_FUNCS)


def test_dashboard_and_verify_render(case, monkeypatch):
    root, _, _ = case
    monkeypatch.setenv("B1_UI_ROOT", str(root))
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception
    assert at.metric[0].value == "1"  # one case
    at.sidebar.radio[0].set_value("Verify").run()
    at.button[0].click().run()
    assert not at.exception
    assert any("MATCH" in m.value for m in at.markdown)


def test_operations_page(case, monkeypatch, tmp_path):
    root, _, _ = case
    monkeypatch.setenv("B1_UI_ROOT", str(root))
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert any("RBAC off" in c.value for c in at.sidebar.caption)
    at.sidebar.radio[0].set_value("Operations").run()
    assert not at.exception
    assert any("merkle_root" in c.value for c in at.code)
    next(b for b in at.button if b.label == "Run audit").click().run()
    assert not at.exception and any("Audit PASS" in s.value for s in at.success)
    next(t for t in at.text_input if t.label.startswith("Backup folder")).set_value(str(tmp_path / "ui_backup")).run()
    next(b for b in at.button if b.label == "Back up now").click().run()
    assert (tmp_path / "ui_backup" / "backup_manifest.json").is_file()
