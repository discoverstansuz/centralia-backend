import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, Request

_WINDOW_SECONDS = 3600
_MAX_REQUESTS = 10
_MAX_TRACKED_CLIENTS = 10_000

_hits: dict[str, deque[float]] = defaultdict(deque)
_lock = Lock()


def _client_ip(request: Request) -> str:
    # Render proksi orqasida haqiqiy mijoz manzili X-Forwarded-For'ning birinchi qismida keladi.
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")


def limit_public_form(request: Request) -> None:
    """Login talab qilmaydigan formalarni spamdan himoya qiladi (bitta IP'dan soatiga 10 ta so'rov)."""
    now = time.monotonic()
    key = _client_ip(request)
    with _lock:
        if len(_hits) > _MAX_TRACKED_CLIENTS:
            _hits.clear()
        hits = _hits[key]
        while hits and now - hits[0] > _WINDOW_SECONDS:
            hits.popleft()
        if len(hits) >= _MAX_REQUESTS:
            raise HTTPException(status_code=429, detail="Juda ko'p so'rov yuborildi. Birozdan keyin urinib ko'ring.")
        hits.append(now)
