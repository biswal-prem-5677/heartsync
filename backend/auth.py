import os

from fastapi import Header, HTTPException
from supabase import create_client

from . import services


def fresh_client():
    # Signing in changes a client's credentials, so never do it on the shared database client.
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SECRET_KEY"])


def verify(token):
    try:
        return services.db().auth.get_user(token).user.id
    except Exception:
        return None


def current_user(authorization: str = Header("")):
    uid = verify(authorization.removeprefix("Bearer ")) if authorization else None
    if not uid:
        raise HTTPException(401, "Please log in.")
    return uid
