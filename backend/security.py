import base64
import hashlib
import os
import re
import time
from collections import defaultdict, deque
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import PlainTextResponse

MAX_BODY = 32_000
page = (Path(__file__).parent.parent / "web" / "index.html").read_text(encoding="utf-8")
script_hash = base64.b64encode(hashlib.sha256(re.search(r"<script>(.*?)</script>", page, re.S)[1].encode()).digest()).decode()
HEADERS = {
    "Content-Security-Policy": (
        f"default-src 'self'; script-src 'sha256-{script_hash}' blob:; worker-src blob:; "
        "style-src 'unsafe-inline'; connect-src 'self' https://api.giphy.com; img-src 'self' https://*.giphy.com; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    ),
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Strict-Transport-Security": "max-age=31536000",
    "Cache-Control": "no-store",
}
attempts = defaultdict(deque)


async def protect(request, call_next):
    length = request.headers.get("content-length", "0")
    if "transfer-encoding" in request.headers or not length.isdigit() or int(length) > (1_100_000 if request.url.path == "/chat" else MAX_BODY):
        response = PlainTextResponse("Request too large.", 413)
    else:
        response = await call_next(request)
    response.headers.update(HEADERS)
    return response


def throttle(key, limit, window=60):
    """In-memory, so it covers one server process."""
    now = time.monotonic()
    if len(attempts) > 10_000:
        attempts.clear()
    seen = attempts[key]
    while seen and now - seen[0] > window:
        seen.popleft()
    if len(seen) >= limit:
        raise HTTPException(429, "Too many attempts. Wait a minute and try again.")
    seen.append(now)


def client_ip(request):
    # On Render, Cloudflare sets this header. X-Forwarded-For can be faked by the caller.
    if os.getenv("RENDER") and request.headers.get("cf-connecting-ip"):
        return request.headers["cf-connecting-ip"]
    return request.client.host if request.client else "unknown"


def guard_auth(request, email):
    """Limit each caller first, so one flooder cannot use up everyone else's attempts."""
    ip = client_ip(request)
    throttle(("ip", ip), 20)
    throttle(("pair", ip, email.lower()), 5)
    throttle(("email", email.lower()), 30)
