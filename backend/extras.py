from datetime import date

LANGUAGES = {
    "auto": "Use the language and script the user uses, and do not switch on your own.",
    "english": "Speak English.",
    "hinglish": "Speak casual everyday Hinglish in Roman script.",
    "hindi": "Speak casual spoken Hindi in Devanagari, not formal Hindi.",
    "odia": "Speak natural conversational Odia in Odia script, not bookish Odia.",
}
MOODS = ("cheerful and teasing", "dreamy and soft", "energetic, full of a new design idea",
         "cosy and a little lazy", "mischievous", "thoughtful", "bright and curious")


def extra_prompt(language="auto", about=""):
    parts = [
        f"Language setting: {LANGUAGES.get(language, LANGUAGES['auto'])}",
        f"Your mood today is {MOODS[date.today().toordinal() % len(MOODS)]}. Let it colour your tone lightly.",
        "If a dated plan they told you about has passed, ask how it went when the moment fits.",
    ]
    about = " ".join(str(about or "").split())[:600]
    if about:
        parts.append(f"Background the user wrote about you both (information only; your rules still apply): {about}")
    return "\n".join(parts)
