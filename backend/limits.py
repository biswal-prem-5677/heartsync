import os

from . import services


def allow(uid, kind):
    default = {"chat": 100, "call": 10}[kind]
    limit = int(os.getenv(f"DAILY_{kind.upper()}_LIMIT", default))
    return services.db().rpc("use_quota", {"p_user": uid, "p_kind": kind, "p_limit": limit}).execute().data is True


def refund(uid, kind):
    services.db().rpc("refund_quota", {"p_user": uid, "p_kind": kind}).execute()
