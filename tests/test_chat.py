from fastapi.testclient import TestClient

from backend import main, services

client = TestClient(main.app)


def test_chat_saves_both_sides(monkeypatch):
    saved = []
    monkeypatch.setattr(services, "history", lambda: [])
    monkeypatch.setattr(services, "reply", lambda past, text, facts: "Hi there")
    monkeypatch.setattr(services, "memories", lambda: [])
    learned = []
    monkeypatch.setattr(services, "remember", lambda text, message_id: learned.append((text, message_id)))
    monkeypatch.setattr(services, "save", lambda role, content: saved.append((role, content)) or len(saved))
    assert client.post("/chat", json={"message": "Hello"}).json() == {"reply": "Hi there"}
    assert saved == [("user", "Hello"), ("companion", "Hi there")]
    assert learned == [("Hello", 1)]


def test_empty_message_rejected():
    assert client.post("/chat", json={"message": ""}).status_code == 422


def test_facts_reach_the_prompt():
    assert "Likes chess" in services.system_prompt([{"id": 1, "content": "Likes chess"}])
