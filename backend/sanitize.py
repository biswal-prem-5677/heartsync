import re

# Emoji ranges only, so Hindi, Odia and other scripts (and their joiners) are left alone.
_E = "[\U0001F000-\U0001FAFF\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF]"
_MOD = "[\uFE0F\u20E3\U0001F3FB-\U0001F3FF]*"
EMOJI = re.compile(f"{_E}{_MOD}(?:\u200D{_E}{_MOD})*")
GIF = re.compile(r"\[\s*(?:GIF|STICKER)\s*:[^\]]*\]?", re.I)


def for_voice(text):
    """Remove GIF tags, emojis and asterisks before text reaches the voice pipeline."""
    text = EMOJI.sub("", GIF.sub("", text or "")).replace("*", "")
    return re.sub(r"[ \t]{2,}", " ", text).strip()
