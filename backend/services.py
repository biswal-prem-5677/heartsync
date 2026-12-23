import os
from functools import lru_cache

from dotenv import load_dotenv
from google import genai
from google.genai import types
from supabase import create_client

from .companion import SYSTEM_PROMPT

load_dotenv()
HISTORY_LIMIT = 20


@lru_cache
def db():
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SECRET_KEY"])


@lru_cache
def llm():
    return genai.Client(api_key=os.environ["GEMINI_API_KEY"])


def history():
    rows = db().table("messages").select("role,content").order("id", desc=True).limit(HISTORY_LIMIT).execute().data
    return rows[::-1]


def save(role, content):
    db().table("messages").insert({"role": role, "content": content}).execute()


def reply(past, text):
    contents = [
        {"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]}
        for m in past + [{"role": "user", "content": text}]
    ]
    result = llm().models.generate_content(
        model=os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite"),
        contents=contents,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
    )
    return result.text
