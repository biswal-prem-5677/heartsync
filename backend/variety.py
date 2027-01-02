"""Stop replies from following a visible pattern."""
import random

from .sanitize import EMOJI, GIF

SHAPES = ("a few words only", "one sentence", "two sentences", "a reaction first, then one thought",
          "a statement with no question")


def variety(past):
    mine = [GIF.sub("", m["content"]).strip() for m in past if m["role"] == "companion"][-6:]
    lines = [f"Shape of this reply: {random.choice(SHAPES)}, unless the message needs more."]
    emojis = sorted({e for text in mine for e in EMOJI.findall(text)})
    if emojis:
        lines.append(f"You used these emojis lately, so do not use them now: {' '.join(emojis)}. Often use none.")
    openers = [" ".join(text.split()[:3]) for text in mine if text]
    if openers:
        lines.append("Do not start like any of these: " + " | ".join(openers))
    if sum("?" in text[-6:] for text in mine) >= 2:
        lines.append("Do not end with a question this time.")
    return "\n".join(lines)
