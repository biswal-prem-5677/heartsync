import os

from fastapi import Header, HTTPException
from supabase import create_client

from . import services


def fresh_client():
    # Signing in changes a client's credentials, so never do it on the shared database client.
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SECRET_KEY"])


def allowed(email):
    listed = {e.strip().lower() for e in os.getenv("ALLOWED_EMAILS", "").split(",") if e.strip()}
    if listed:
        return (email or "").lower() in listed
    return not os.getenv("RENDER")  # a hosted server with no list lets nobody in


def verify(token):
    try:
        user = services.db().auth.get_user(token).user
        return user.id if allowed(user.email) else None
    except Exception:
        return None


def current_user(authorization: str = Header("")):
    uid = verify(authorization.removeprefix("Bearer ")) if authorization else None
    if not uid:
        raise HTTPException(401, "Please log in.")
    return uid
