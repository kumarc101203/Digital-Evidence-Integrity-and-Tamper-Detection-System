import pytest

from b1evidence import rbac
from b1evidence.api.app import create_app


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.delenv("B1_API_TOKEN", raising=False)
    monkeypatch.delenv("B1_API_ROLE", raising=False)


def test_open_without_token(case):
    root, _, _ = case
    c = create_app(root).test_client()
    assert c.get("/chain").status_code == 200
    assert c.get("/whoami").get_json()["auth"] is False


def test_token_required(case, monkeypatch):
    root, _, _ = case
    monkeypatch.setenv("B1_API_TOKEN", "tok123")
    monkeypatch.setenv("B1_API_ROLE", "admin")
    c = create_app(root).test_client()
    good = {"Authorization": "Bearer tok123"}
    for path in ("/evidence", "/verify/C1", "/export/C1", "/chain", "/whoami", "/audit/C1", "/nope"):
        assert c.get(path).status_code == 401, path
        assert c.get(path, headers={"Authorization": "Bearer wrong"}).status_code == 401, path
        assert c.get(path, headers={"Authorization": "tok123"}).status_code == 401, path
    assert c.post("/evidence", json={}).status_code == 401
    assert c.get("/chain", headers=good).status_code == 200
    assert c.get("/nope", headers=good).status_code == 404
    assert c.get("/whoami", headers=good).get_json()["actor"] == "api"
    assert c.get("/audit/C1", headers=good).get_json()["ok"] is True


def test_token_role_reviewer(case, monkeypatch):
    root, _, _ = case
    monkeypatch.setenv("B1_API_TOKEN", "tok123")
    monkeypatch.setenv("B1_API_ROLE", "reviewer")
    c = create_app(root).test_client()
    h = {"Authorization": "Bearer tok123"}
    r = c.post("/evidence", json={"case_id": "C1", "evidence_id": "N", "inbox_file": "a", "examiner": "t"}, headers=h)
    assert r.status_code == 403
    assert c.get("/verify/C1", headers=h).status_code == 200


def test_user_tokens_and_signed_export(case):
    root, _, _ = case
    rbac.add_user(root, "ann", "admin", token="annTok")
    rbac.add_user(root, "rev", "reviewer", token="revTok")
    c = create_app(root).test_client()
    assert c.get("/chain").status_code == 401
    ann, rev = {"Authorization": "Bearer annTok"}, {"Authorization": "Bearer revTok"}
    assert c.get("/whoami", headers=rev).get_json() == {"actor": "rev", "role": "reviewer", "rbac": True, "auth": True}
    assert c.post("/evidence", json={}, headers=rev).status_code == 403
    assert c.post("/evidence", json={}, headers=ann).status_code == 400  # allowed, then rejected as bad input
    rep = c.get("/export/C1?sign=1", headers=ann).get_json()
    assert rep["report_signature"]["algorithm"] == "Ed25519"
    assert "report_signature" not in c.get("/export/C1", headers=ann).get_json()


def test_rbac_without_token_denies_unknown_api_actor(case):
    root, _, _ = case
    rbac.add_user(root, "ann", "admin")
    assert create_app(root).test_client().get("/chain").status_code == 403
