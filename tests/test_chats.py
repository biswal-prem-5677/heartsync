from fastapi.testclient import TestClient

from backend import main, services
from benchmark.store import Store

client = TestClient(main.app)


def test_each_chat_keeps_its_own_messages(monkeypatch):
    store = Store()
    monkeypatch.setattr(services, "db", lambda: store)
    main.app.dependency_overrides[main.auth.current_user] = lambda: "u1"
    services.save("u1", "user", "in main")
    chat = client.post("/chats").json()["id"]
    services.save("u1", "user", "in second", chat=chat)
    shown = lambda query: [m["content"] for m in client.get("/history" + query).json()]
    assert shown("") == ["in main"] and shown(f"?chat={chat}") == ["in second"]
    assert len(services.history("u1", chat="all")) == 2
    main.app.dependency_overrides[main.auth.current_user] = lambda: "u2"
    assert client.get(f"/history?chat={chat}").status_code == 404
    main.app.dependency_overrides[main.auth.current_user] = lambda: "u1"
