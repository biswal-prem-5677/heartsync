from backend import bonds, services
from backend.characters import CHARACTERS, SPEECH


def test_relationship_needs_both_talk_and_time(monkeypatch):
    def stage(turns, days):
        monkeypatch.setattr(bonds, "bond", lambda uid, who: (turns, days))
        return bonds.stage_prompt("u1")

    assert "just met" in stage(0, 0) and "just met" in stage(500, 1)
    assert "friends" in stage(20, 2) and "a crush" in stage(60, 4) and "together" in stage(150, 7)
    assert "together" in bonds.stage_prompt("u1", pace="dating")


def test_every_character_has_their_own_way_of_talking():
    assert set(SPEECH) == set(CHARACTERS) and len(set(SPEECH.values())) == 20
    assert SPEECH["kabir"] in services.chat_prompt([], who="kabir")
