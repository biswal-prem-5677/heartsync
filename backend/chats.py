from fastapi import APIRouter, Depends, HTTPException

from . import auth, services

MAX_CHATS = 100
router = APIRouter()


def table():
    return services.db().table("conversations")


def listing(uid):
    return table().select("id,title").eq("user_id", uid).order("id", desc=True).limit(MAX_CHATS).execute().data


def options(uid, chat):
    """Keyword arguments for history and save. Refuses a chat that is not this user's."""
    if not chat:
        return {}
    if not table().select("id").eq("user_id", uid).eq("id", chat).execute().data:
        raise HTTPException(404, "Chat not found.")
    return {"chat": chat}


def name_from(uid, chat, message):
    title = " ".join(message.split())[:40]
    table().update({"title": title}).eq("user_id", uid).eq("id", chat).eq("title", "New chat").execute()


@router.get("/chats")
def get_chats(uid: str = Depends(auth.current_user)):
    return listing(uid)


@router.post("/chats")
def new_chat(uid: str = Depends(auth.current_user)):
    if len(listing(uid)) >= MAX_CHATS:
        raise HTTPException(429, "Delete an old chat first.")
    return {"id": table().insert({"user_id": uid}).execute().data[0]["id"]}


@router.delete("/chats/{chat_id}", status_code=204)
def remove_chat(chat_id: int, uid: str = Depends(auth.current_user)):
    # The database also removes its messages, and the facts learned from them.
    table().delete().eq("user_id", uid).eq("id", chat_id).execute()
