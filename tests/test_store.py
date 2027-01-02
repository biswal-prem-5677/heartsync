from fastapi.testclient import TestClient

from backend import main, services
from benchmark.store import Store

client = TestClient(main.app)


def test_report_is_saved_for_the_signed_in_user(monkeypatch):
    store = Store()
    store.tables["reports"] = []
    monkeypatch.setattr(services, "db", lambda: store)
    main.app.dependency_overrides[main.auth.current_user] = lambda: "u1"
    assert client.post("/report", json={"content": "bad reply"}).status_code == 204
    assert store.tables["reports"][0]["user_id"] == "u1"


def test_asset_links_and_robots(monkeypatch):
    assert client.get("/.well-known/assetlinks.json").json() == []
    monkeypatch.setenv("ANDROID_PACKAGE", "app.heartsync")
    monkeypatch.setenv("ANDROID_CERT_SHA256", "AA:BB")
    assert client.get("/.well-known/assetlinks.json").json()[0]["target"]["package_name"] == "app.heartsync"
    assert "User-agent" in client.get("/robots.txt").text
