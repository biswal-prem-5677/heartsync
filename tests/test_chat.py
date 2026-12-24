from fastapi.testclient import TestClient

from backend import main, services

client = TestClient(main.app)
main.app.dependency_overrides[main.auth.current_user] = lambda: "u1"


def test_chat_saves_both_sides(monkeypatch):
    saved = []
    monkeypatch.setattr(services, "history", lambda uid: [])
    monkeypatch.setattr(services, "reply_stream", lambda *args: iter(["Hi ", "there"]))
    monkeypatch.setattr(services, "memories", lambda uid: [])
    learned = []
    monkeypatch.setattr(services, "remember", lambda uid, text, message_id: learned.append((text, message_id)))
    monkeypatch.setattr(services, "save", lambda uid, role, content: saved.append((role, content)) or len(saved))
    assert client.post("/chat", json={"message": "Hello"}).text == "Hi there"
    assert saved == [("user", "Hello"), ("companion", "Hi there")]
    assert learned == [("Hello", 1)]


def test_empty_message_rejected():
    assert client.post("/chat", json={"message": ""}).status_code == 422


def test_facts_reach_the_prompt():
    assert "Likes chess" in services.system_prompt([{"id": 1, "content": "Likes chess"}])


def test_data_needs_a_login():
    main.app.dependency_overrides.clear()
    assert client.get("/history").status_code == 401
    assert client.get("/memories").status_code == 401
    main.app.dependency_overrides[main.auth.current_user] = lambda: "u1"


def test_daily_limit(monkeypatch):
    monkeypatch.setattr(main.limits, "allow", lambda uid, kind: False)
    assert client.post("/chat", json={"message": "Hi"}).status_code == 429


def test_delete_removes_only_own_data(monkeypatch):
    wiped = []
    monkeypatch.setattr(services, "delete_all", wiped.append)
    assert client.delete("/data").status_code == 204
    assert wiped == ["u1"]


def test_allow_list(monkeypatch):
    monkeypatch.setenv("RENDER", "true")
    monkeypatch.delenv("ALLOWED_EMAILS", raising=False)
    assert not main.auth.allowed("a@example.com")
    monkeypatch.setenv("ALLOWED_EMAILS", "a@example.com")
    assert main.auth.allowed("A@example.com")
    assert not main.auth.allowed("b@example.com")


def test_spaces_only_rejected():
    assert client.post("/chat", json={"message": "   "}).status_code == 422


def test_prompt_has_date_and_memory_date():
    prompt = services.system_prompt([{"content": "Interview Friday", "created_at": "2026-12-20T10:00:00"}])
    assert "for the user" in prompt and "told on 2026-12-20" in prompt
