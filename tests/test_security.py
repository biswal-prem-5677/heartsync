from fastapi.testclient import TestClient

from backend import auth, main, security

client = TestClient(main.app)


def test_headers_and_hidden_docs():
    headers = client.get("/").headers
    assert headers["x-frame-options"] == "DENY" and "sha256-" in headers["content-security-policy"]
    assert client.get("/docs").status_code == 404 and client.get("/openapi.json").status_code == 404


def test_password_guessing_is_slowed(monkeypatch):
    security.attempts.clear()

    def refuse():
        raise ValueError

    monkeypatch.setattr(auth, "fresh_client", refuse)
    body = {"email": "v@example.com", "password": "wrongpass"}
    codes = [client.post("/login", json=body).status_code for _ in range(6)]
    assert codes == [401] * 5 + [429]
    security.attempts.clear()


def test_large_body_rejected():
    assert client.post("/login", content=b"x" * 50_000).status_code == 413
