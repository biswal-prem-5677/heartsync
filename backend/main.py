import base64
import logging
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from itertools import chain
from starlette.background import BackgroundTask
from pydantic import BaseModel, Field, StringConstraints
from typing import Annotated

from . import auth, bonds, chats, limits, memory, security, services, voice
from .extras import extra_prompt

app = FastAPI(title="HeartSync", docs_url=None, redoc_url=None, openapi_url=None)
app.middleware("http")(security.protect)
app.include_router(chats.router)
app.add_api_websocket_route("/call", voice.call)
PAGE = Path(__file__).parent.parent / "web" / "index.html"


class ChatIn(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
    style: str = "warm"
    offset: int = 0
    name: str = Field("", max_length=20)
    who: str = Field("aria", max_length=10)
    age: str = Field("25-34", max_length=6)
    pace: str = Field("natural", max_length=8)
    chat: int | None = None
    language: str = Field("auto", max_length=10)
    about: str = Field("", max_length=600)
    image: str = Field("", max_length=1_000_000, pattern=r"^[A-Za-z0-9+/=]*$")


@app.get("/")
def index():
    return FileResponse(PAGE)


class Login(BaseModel):
    email: str = Field(max_length=200)
    password: str = Field(min_length=8, max_length=200)


def tokens(session):
    if not session:
        return {"token": None}
    return {"token": session.access_token, "refresh": session.refresh_token}


class Signup(Login):
    adult: bool = False


@app.post("/signup")
def signup(body: Signup, request: Request):
    if not body.adult:
        raise HTTPException(403, "You must confirm that you are 18 or older.")
    security.guard_auth(request, body.email)
    if not auth.allowed(body.email):
        raise HTTPException(403, "Sign-up is by invitation only.")
    try:
        session = auth.fresh_client().auth.sign_up(body.model_dump(exclude={"adult"})).session
    except Exception:
        logging.exception("sign up failed")
        raise HTTPException(400, "Could not sign up.")
    return tokens(session)


@app.post("/login")
def login(body: Login, request: Request):
    security.guard_auth(request, body.email)
    if not auth.allowed(body.email):
        raise HTTPException(403, "This email is not invited.")
    try:
        session = auth.fresh_client().auth.sign_in_with_password(body.model_dump()).session
    except Exception:
        raise HTTPException(401, "Wrong email or password, or email not confirmed.")
    return tokens(session)


class Refresh(BaseModel):
    refresh: str = Field(max_length=2000)


@app.post("/refresh")
def refresh(body: Refresh, request: Request):
    security.throttle(("refresh", security.client_ip(request)), 30)
    try:
        session = auth.fresh_client().auth.refresh_session(body.refresh).session
    except Exception:
        raise HTTPException(401, "Please log in again.")
    return tokens(session)


@app.get("/history")
def get_history(chat: int | None = None, uid: str = Depends(auth.current_user)):
    return services.history(uid, 200, **chats.options(uid, chat))


class Memory(BaseModel):
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


@app.patch("/memories/{memory_id}", status_code=204)
def change_memory(memory_id: int, body: Memory, uid: str = Depends(auth.current_user)):
    services.edit_memory(uid, memory_id, body.content)


class CheckIn(BaseModel):
    style: str = "warm"
    offset: int = 0
    name: str = Field("", max_length=20)
    who: str = Field("aria", max_length=10)
    age: str = Field("25-34", max_length=6)
    pace: str = Field("natural", max_length=8)
    chat: int | None = None
    language: str = Field("auto", max_length=10)
    about: str = Field("", max_length=600)


OPENER = ("(The user just opened the app after a while. Greet them first in one short, warm, playful message, "
          "using something you know if it fits. No guilt and no remarks about how long they were away.)")


@app.post("/checkin")
def checkin(body: CheckIn, uid: str = Depends(auth.current_user)):
    where = chats.options(uid, body.chat)
    past = services.history(uid, **where)
    if past:
        last = datetime.fromisoformat(past[-1]["created_at"].replace("Z", "+00:00"))
        if datetime.now(timezone.utc) - last < timedelta(hours=12):
            return {"message": None}
    if not limits.allow(uid, "chat"):
        return {"message": None}
    try:
        message = "".join(services.reply_stream(
            past, OPENER, memory.recall(uid, "recent plans, events and feelings"), body.style, body.offset, body.name,
            extra_prompt(body.language, body.about) + "\n" + bonds.stage_prompt(uid, body.who, body.pace), **cast(body)))
        services.save(uid, "companion", message, **where)
    except Exception:
        failed(uid)
        return {"message": None}
    return {"message": message}


class Report(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    who: str = Field("aria", max_length=10)


@app.post("/report", status_code=204)
def report(body: Report, uid: str = Depends(auth.current_user)):
    security.throttle(("report", uid), 10)
    services.db().table("reports").insert({"user_id": uid, "who": body.who, "content": body.content}).execute()


@app.get("/.well-known/assetlinks.json")
def asset_links():
    # Proves to Android that the Play Store app and this site belong together.
    package, print_ = os.getenv("ANDROID_PACKAGE"), os.getenv("ANDROID_CERT_SHA256")
    if not (package and print_):
        return []
    return [{"relation": ["delegate_permission/common.handle_all_urls"], "target": {
        "namespace": "android_app", "package_name": package, "sha256_cert_fingerprints": print_.split(",")}}]


@app.get("/config")
def config(uid: str = Depends(auth.current_user)):
    # GIPHY expects searches from the browser; its key identifies the app and is not a secret.
    return {"giphy_key": os.getenv("GIPHY_API_KEY", "")}


@app.get("/export")
def export(uid: str = Depends(auth.current_user)):
    return {"messages": services.history(uid, 1000, chat="all"), "memories": services.memories(uid)}


@app.delete("/data", status_code=204)
def delete_data(uid: str = Depends(auth.current_user)):
    services.delete_all(uid)


@app.delete("/account", status_code=204)
def delete_account(uid: str = Depends(auth.current_user)):
    # The database removes this user's messages, memories and usage with the account.
    services.db().auth.admin.delete_user(uid)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/memories")
def get_memories(uid: str = Depends(auth.current_user)):
    return services.memories(uid)


@app.delete("/memories/{memory_id}", status_code=204)
def remove_memory(memory_id: int, uid: str = Depends(auth.current_user)):
    services.delete_memory(uid, memory_id)


def extract(uid, text, message_id):
    # A quoted reply starts with "> ": those words are not the user's own facts.
    text = "\n".join(line for line in text.split("\n") if not line.startswith("> "))
    try:
        services.remember(uid, text, message_id)
    except Exception:
        logging.exception("memory extraction failed")


@app.post("/logout", status_code=204)
def logout(authorization: str = Header(""), uid: str = Depends(auth.current_user)):
    auth.fresh_client().auth.admin.sign_out(authorization.removeprefix("Bearer "))


def failed(uid):
    logging.exception("chat failed")
    limits.refund(uid, "chat")


def cast(body):
    chosen = {"who": body.who, "age": body.age}
    return {} if chosen == {"who": "aria", "age": "25-34"} else chosen


@app.post("/chat")
def chat(body: ChatIn, uid: str = Depends(auth.current_user)):
    if not limits.allow(uid, "chat"):
        raise HTTPException(429, "Daily message limit reached.")
    where = chats.options(uid, body.chat)
    try:
        parts = services.reply_stream(
            services.history(uid, **where), body.message, memory.recall(uid, body.message), body.style, body.offset, body.name,
            extra_prompt(body.language, body.about) + "\n" + bonds.stage_prompt(uid, body.who, body.pace), base64.b64decode(body.image) if body.image else None, **cast(body))
        first = next(parts)  # fail with a clear status before the response starts
    except Exception:
        failed(uid)
        raise HTTPException(502, "Aria couldn't reply just now. Please try again.")
    saved = []

    def stream():
        answer = ""
        try:
            for part in chain([first], parts):
                answer += part
                yield part
            bonds.grow(uid, body.who)
            saved.append(services.save(uid, "user", body.message, **where))
            services.save(uid, "companion", answer, **where)
            if where:
                chats.name_from(uid, body.chat, body.message)
        except Exception:
            failed(uid)
            raise

    def learn():
        if saved:
            extract(uid, body.message, saved[0])

    return StreamingResponse(stream(), media_type="text/plain; charset=utf-8", background=BackgroundTask(learn))


FILES = {"manifest.webmanifest", "icon-192.png", "icon-512.png", "privacy.html", "robots.txt"}


@app.get("/{name}")
def static_file(name: str):
    if name not in FILES:
        raise HTTPException(404)
    return FileResponse(PAGE.parent / name)
