"""Long-term memory: learn facts, retire outdated ones, and recall the relevant few."""
import logging
import math
import os

from google.genai import types
from pydantic import BaseModel

from . import services

TOP, NEWEST = 12, 4
PROMPT = """From the user's message, extract changes to what is known about them.
add: lasting facts the user explicitly states about themselves, each a short sentence. Do not guess or infer.
Keep only what a partner would want to remember weeks later: their life, people, likes, plans and feelings that last.
Skip passing moods, remarks about this app, the AI or testing, requests made to you, things just sent or about to be
sent, passwords, ID and payment numbers, and anything already known. Most messages add nothing.
replaces: ids of known facts that this message shows are no longer true. An added fact must say what is true now."""


class Changes(BaseModel):
    add: list[str]
    replaces: list[int]


def embed(texts):
    result = services.llm().models.embed_content(
        model=os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001"),
        contents=texts,
        config=types.EmbedContentConfig(output_dimensionality=768),
    )
    return [e.values for e in result.embeddings]


def similarity(a, b):
    return sum(x * y for x, y in zip(a, b)) / (math.hypot(*a) * math.hypot(*b) or 1)


def recall(uid, query):
    facts = services.memories(uid)
    if len(facts) <= TOP:
        return facts
    try:
        stored = services.embeddings(uid)
        missing = [f for f in facts if not stored.get(f["id"])][:100]  # new, edited or older rows
        if missing:
            for fact, vector in zip(missing, embed([f["content"] for f in missing])):
                stored[fact["id"]] = vector
                services.set_embedding(uid, fact["id"], vector)
        target = embed([query])[0]
        ranked = sorted(facts, key=lambda f: similarity(stored.get(f["id"]) or [], target), reverse=True)
    except Exception:
        logging.exception("memory search failed, using the newest facts")
        return facts[-(TOP + NEWEST):]
    chosen = {f["id"] for f in ranked[:TOP] + facts[-NEWEST:]}
    return [f for f in facts if f["id"] in chosen]
