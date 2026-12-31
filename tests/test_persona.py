from fastapi.testclient import TestClient

from backend import main, services, voice
from backend.sanitize import for_voice

client = TestClient(main.app)


def test_prompts_differ_by_mode():
    facts = [{"content": "Has an interview Friday"}]
    text, spoken = services.chat_prompt(facts), services.voice_prompt(facts)
    assert "[GIF: shy smile]" in text and "[GIF:" not in spoken
    for prompt in (text, spoken):
        assert "25, an independent graphic designer" in prompt and "interview Friday" in prompt


def test_voice_text_is_cleaned_but_indian_scripts_kept():
    assert for_voice("Hey *you* \u2764\ufe0f\U0001F648 [GIF: shy smile]") == "Hey you"
    for word in ("क्\u200dष नमस्ते", "ନମସ୍କାର"):
        assert for_voice(word) == word


def test_call_history_and_saved_transcripts_are_clean(monkeypatch):
    saved = []
    monkeypatch.setattr(services, "memories", lambda uid: [])
    monkeypatch.setattr(services, "history", lambda uid: [{"role": "companion", "content": "Hi \U0001F525 [GIF: wink]"}])
    monkeypatch.setattr(services, "save", lambda *args: saved.append(args) or 1)
    monkeypatch.setattr(services, "remember", lambda *args: None)
    instruction = voice.live_config("u1").system_instruction
    assert instruction.endswith("companion: Hi") and "\U0001F525 [" not in instruction
    voice.store("u1", "hello", "Hey *there* \U0001F60F")
    assert saved == [("u1", "user", "hello", "voice"), ("u1", "companion", "Hey there", "voice")]


def test_config_needs_login():
    main.app.dependency_overrides.clear()
    assert client.get("/config").status_code == 401


def test_quoted_words_are_not_learned_as_facts(monkeypatch):
    learned = []
    monkeypatch.setattr(services, "remember", lambda uid, text, message_id: learned.append(text))
    main.extract("u1", "> I love olives\nme too, and chess", 1)
    assert learned == ["me too, and chess"]


def test_both_modes_are_romantic_not_formal():
    for prompt in (services.chat_prompt([]), services.voice_prompt([])):
        assert 'say "tum", never "aap"' in prompt and "not a helper, teacher or translator" in prompt
