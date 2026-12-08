import hmac
import time
from collections import defaultdict, deque

from fastapi import Header, HTTPException, Request

from .config import settings

_hits = defaultdict(deque)


def _rate_limit(request: Request):
    key = request.client.host if request.client else "unknown"
    now = time.monotonic()
    q = _hits[key]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= settings.rate_limit_per_min:
        raise HTTPException(429, "Rate limit exceeded", headers={"Retry-After": "60"})
    q.append(now)


async def require_auth(request: Request, x_ultron_token: str = Header(default="")):
    _rate_limit(request)
    if not settings.app_token:
        raise HTTPException(503, "ULTRON_APP_TOKEN is not configured on the server")
    if not hmac.compare_digest(x_ultron_token.encode(), settings.app_token.encode()):
        raise HTTPException(401, "Invalid token")
