import logging
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import services, voice

app = FastAPI(title="HeartSync")
app.add_api_websocket_route("/call", voice.call)
PAGE = Path(__file__).parent.parent / "web" / "index.html"


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


@app.get("/")
def index():
    return FileResponse(PAGE)


@app.get("/history")
def get_history():
    return services.history()


@app.get("/memories")
def get_memories():
    return services.memories()


@app.delete("/memories/{memory_id}", status_code=204)
def remove_memory(memory_id: int):
    services.delete_memory(memory_id)


def extract(text, message_id):
    try:
        services.remember(text, message_id)
    except Exception:
        logging.exception("memory extraction failed")


@app.post("/chat")
def chat(body: ChatIn, tasks: BackgroundTasks):
    try:
        answer = services.reply(services.history(), body.message, services.memories())
        if not answer:
            raise ValueError("empty reply from model")
        message_id = services.save("user", body.message)
        services.save("companion", answer)
    except Exception:
        logging.exception("chat failed")
        raise HTTPException(502, "Could not get a reply. Check the server log.")
    tasks.add_task(extract, body.message, message_id)
    return {"reply": answer}
