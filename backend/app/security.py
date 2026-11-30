"""Resource limits for the single-process local research API."""

from collections import deque
from time import monotonic

from fastapi import Request
from fastapi.responses import JSONResponse


def reject(status, message, headers=None):
    return JSONResponse({"detail": message}, status_code=status, headers=headers)


async def protect(request: Request, call_next):
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if (
            not size.isascii()
            or not size.isdecimal()
            or request.headers.get("transfer-encoding")
        ):
            return reject(411, "A request length is required")
        if len(size) > 5 or int(size) > 16384:
            return reject(413, "Request too large")
    path = request.url.path
    if path.startswith("/api/"):
        # One local dashboard shares this budget; forwarded client headers are ignored.
        group = "quotes" if path.startswith("/api/data/quote/") else "research"
        limit = 6 if group == "quotes" else 120
        window = request.app.state.windows.setdefault(group, deque())
        now = monotonic()
        while window and window[0] <= now - 60:
            window.popleft()
        if len(window) >= limit:
            return reject(429, "Please retry later", {"Retry-After": "60"})
        window.append(now)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    if path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response
