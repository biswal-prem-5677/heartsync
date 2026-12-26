from datetime import datetime, timezone

from fastapi.testclient import TestClient

from backend import main, services, voice
from backend.extras import extra_prompt

client = TestClient(main.app)


def test_language_and_backstory_in_prompt():
    text = extra_prompt("odia", "We met at a cafe")
    assert "Odia script" in text and "We met at a cafe" in text
    assert "do not switch" in extra_prompt("klingon")


def test_call_config_has_pause_setting(monkeypatch):
    monkeypatch.setattr(services, "memories", lambda uid: [])
    monkeypatch.setattr(services, "history", lambda uid: [])
    config = voice.live_config("u1", extra="EXTRA")
    assert config.realtime_input_config.automatic_activity_detection.silence_duration_ms == 500
    assert config.system_instruction.endswith("EXTRA")


def test_photo_reaches_model_and_checkin_waits(monkeypatch):
    main.app.dependency_overrides[main.auth.current_user] = lambda: "u1"
    seen, saved = [], []
    monkeypatch.setattr(services, "history", lambda uid: [])
    monkeypatch.setattr(services, "memories", lambda uid: [])
    monkeypatch.setattr(services, "reply_stream", lambda *args: seen.append(args) or iter(["hey"]))
    monkeypatch.setattr(services, "save", lambda *args: saved.append(args) or 1)
    monkeypatch.setattr(services, "remember", lambda *args: None)
    assert client.post("/chat", json={"message": "look", "image": "aGk="}).text == "hey"
    assert seen[-1][-1] == b"hi"
    assert client.post("/checkin", json={}).json() == {"message": "hey"}
    now = datetime.now(timezone.utc).isoformat()
    monkeypatch.setattr(services, "history", lambda uid: [{"role": "user", "content": "x", "created_at": now}])
    assert client.post("/checkin", json={}).json() == {"message": None}
