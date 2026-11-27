from b1evidence.api.app import create_app


def test_api(case):
    root, _, _ = case
    c = create_app(root).test_client()
    assert len(c.get("/evidence?case_id=C1").get_json()) == 3
    r = c.get("/verify/C1")
    assert r.status_code == 200 and r.get_json()["ok"]
    assert c.get("/export/C1?format=json").get_json()["case_id"] == "C1"
    assert c.get("/chain").get_json()["ok"]
    assert c.get("/verify/bad id").status_code in (400, 404)


def test_api_register_and_traversal(case, tmp_path):
    root, _, _ = case
    app = create_app(root)
    c = app.test_client()
    inbox = tmp_path / "root" / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    (inbox / "new.txt").write_bytes(b"hello")
    ok = c.post("/evidence", json={"case_id": "C1", "evidence_id": "N1", "inbox_file": "new.txt", "examiner": "t"})
    assert ok.status_code == 201
    secret = tmp_path / "secret.txt"
    secret.write_bytes(b"s")
    for bad in ("../../secret.txt", str(secret), "..\\..\\secret.txt"):
        r = c.post("/evidence", json={"case_id": "C1", "evidence_id": "N2", "inbox_file": bad, "examiner": "t"})
        assert r.status_code == 400
