from backend import services
from backend.characters import AGES, CHARACTERS, persona
from backend.companion import VOICES
from backend.sanitize import for_voice
from backend.variety import variety


def test_ten_adult_characters_with_real_voices():
    assert len(CHARACTERS) == 10 and all(c[5] in VOICES for c in CHARACTERS.values())
    assert all(years >= 18 for years, _ in AGES.values())


def test_character_and_age_shape_the_prompt():
    text = services.chat_prompt([], name="", who="kabir", age="46+")
    assert "You are Kabir, 50," in text and "masculine" in text and "no slang" in text
    assert persona("nobody", "5").startswith("You are Aria, 25,")


def test_variety_bans_recent_patterns():
    past = [{"role": "companion", "content": "Arey jaan, kya hua? \U0001F648"}] * 2
    text = variety(past)
    assert "\U0001F648" in text and "Arey jaan, kya" in text and "Do not end with a question" in text
    assert for_voice("hi [STICKER: hug]") == "hi"
