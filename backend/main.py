import logging
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, StringConstraints
from typing import Annotated

from . import auth, limits, security, services, voice

app = FastAPI(title="HeartSync", docs_url=None, redoc_url=None, openapi_url=None)
app.middleware("http")(security.protect)
app.add_api_websocket_route("/call", voice.call)
PAGE = Path(__file__).parent.parent / "web" / "index.html"


class ChatIn(BaseModel):
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
    style: str = "warm"
    offset: int = 0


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


@app.post("/signup")
def signup(body: Login):
    security.throttle("auth", 60)
    security.throttle(body.email.lower(), 5)
    if not auth.allowed(body.email):
        raise HTTPException(403, "Sign-up is by invitation only.")
    try:
        session = auth.fresh_client().auth.sign_up(body.model_dump()).session
    except Exception:
        logging.exception("sign up failed")
        raise HTTPException(400, "Could not sign up.")
    return tokens(session)


@app.post("/login")
def login(body: Login):
    security.throttle("auth", 60)
    security.throttle(body.email.lower(), 5)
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
def refresh(body: Refresh):
    security.throttle("refresh", 120)
    try:
        session = auth.fresh_client().auth.refresh_session(body.refresh).session
    except Exception:
        raise HTTPException(401, "Please log in again.")
    return tokens(session)


@app.get("/history")
def get_history(uid: str = Depends(auth.current_user)):
    return services.history(uid, 200)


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
    try:
        services.remember(uid, text, message_id)
    except Exception:
        logging.exception("memory extraction failed")


@app.post("/chat")
def chat(body: ChatIn, tasks: BackgroundTasks, uid: str = Depends(auth.current_user)):
    if not limits.allow(uid, "chat"):
        raise HTTPException(429, "Daily message limit reached.")
    try:
        answer = services.reply(services.history(uid), body.message, services.memories(uid), body.style, body.offset)
        if not answer:
            raise ValueError("empty reply from model")
        message_id = services.save(uid, "user", body.message)
        services.save(uid, "companion", answer)
    except Exception:
        logging.exception("chat failed")
        limits.refund(uid, "chat")
        raise HTTPException(502, "Could not get a reply. Check the server log.")
    tasks.add_task(extract, uid, body.message, message_id)
    return {"reply": answer}
