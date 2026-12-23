from fastapi.testclient import TestClient

from backend import main, services

client = TestClient(main.app)


def test_chat_saves_both_sides(monkeypatch):
    saved = []
    monkeypatch.setattr(services, "history", lambda: [])
    monkeypatch.setattr(services, "reply", lambda past, text: "Hi there")
    monkeypatch.setattr(services, "save", lambda role, content: saved.append((role, content)))
    assert client.post("/chat", json={"message": "Hello"}).json() == {"reply": "Hi there"}
    assert saved == [("user", "Hello"), ("companion", "Hi there")]


def test_empty_message_rejected():
    assert client.post("/chat", json={"message": ""}).status_code == 422
