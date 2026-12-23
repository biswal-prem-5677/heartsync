import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import services

app = FastAPI(title="HeartSync")
PAGE = Path(__file__).parent.parent / "web" / "index.html"


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


@app.get("/")
def index():
    return FileResponse(PAGE)


@app.get("/history")
def get_history():
    return services.history()


@app.post("/chat")
def chat(body: ChatIn):
    try:
        answer = services.reply(services.history(), body.message)
        if not answer:
            raise ValueError("empty reply from model")
        services.save("user", body.message)
        services.save("companion", answer)
    except Exception:
        logging.exception("chat failed")
        raise HTTPException(502, "Could not get a reply. Check the server log.")
    return {"reply": answer}
