from b1evidence.cli import main


def test_serve_non_loopback_needs_token(tmp_path, monkeypatch):
    monkeypatch.delenv("B1_API_TOKEN", raising=False)
    assert main(["--root", str(tmp_path), "serve", "--host", "0.0.0.0"]) == 2


def test_serve_non_loopback_with_token_binds(tmp_path, monkeypatch):
    monkeypatch.setenv("B1_API_TOKEN", "t")
    calls = []
    monkeypatch.setattr("b1evidence.api.app.run", lambda *a: calls.append(a))
    assert main(["--root", str(tmp_path), "serve", "--host", "0.0.0.0", "--port", "5001"]) == 0
    assert calls[0][1:] == (5001, "0.0.0.0")