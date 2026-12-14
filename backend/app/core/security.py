import hmac
import time
from collections import defaultdict, deque

from fastapi import Header, HTTPException, Request

from .config import settings

_hits = defaultdict(deque)
_failed_hits = defaultdict(deque)
_last_cleanup = 0.0


def _cleanup_expired(now):
    global _last_cleanup

    if now - _last_cleanup < 60:
        return

    for bucket in (_hits, _failed_hits):
        for key, q in list(bucket.items()):
            while q and now - q[0] > 60:
                q.popleft()
            if not q:
                del bucket[key]

    _last_cleanup = now


def _rate_limit(request: Request, bucket, limit: int):
    key = request.client.host if request.client else "unknown"
    now = time.monotonic()

    _cleanup_expired(now)

    q = bucket[key]
    while q and now - q[0] > 60:
        q.popleft()

    if len(q) >= limit:
        raise HTTPException(
            429,
            "Rate limit exceeded",
            headers={"Retry-After": "60"},
        )

    q.append(now)


async def require_auth(
    request: Request,
    x_ultron_token: str = Header(default=""),
):
    if not settings.app_token:
        raise HTTPException(
            503,
            "ULTRON_APP_TOKEN is not configured on the server",
        )

    if not hmac.compare_digest(
        x_ultron_token.encode(),
        settings.app_token.encode(),
    ):
        _rate_limit(request, _failed_hits, 10)
        raise HTTPException(401, "Invalid token")

    _rate_limit(request, _hits, settings.rate_limit_per_min)
