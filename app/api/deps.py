from collections import defaultdict, deque
from threading import Lock
from time import monotonic
from fastapi import Header, HTTPException, Request, status
from typing import Optional
from app.config import get_settings

settings = get_settings()
_rate_limit_requests = defaultdict(deque)
_rate_limit_lock = Lock()
_RATE_LIMIT = 10
_RATE_WINDOW_SECONDS = 60

def verify_rate_limit(request: Request):
    # Rate limit authenticated service traffic; local unauthenticated development stays usable.
    if not settings.internal_api_key:
        return
    key = request.headers.get("x-internal-key") or (request.client.host if request.client else "unknown")
    now = monotonic()
    with _rate_limit_lock:
        timestamps = _rate_limit_requests[key]
        while timestamps and now - timestamps[0] >= _RATE_WINDOW_SECONDS:
            timestamps.popleft()
        if len(timestamps) >= _RATE_LIMIT:
            retry_after = int(_RATE_WINDOW_SECONDS - (now - timestamps[0])) + 1
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Terlalu banyak permintaan.",
                headers={"Retry-After": str(retry_after)},
            )
        timestamps.append(now)

def verify_internal_auth(x_internal_key: Optional[str] = Header(default=None, alias="x-internal-key")):
    """
    Validates internal service-to-service key if configured in environment.
    Allows seamless local testing when INTERNAL_API_KEY is unset.
    """
    if settings.internal_api_key:
        if not x_internal_key or x_internal_key != settings.internal_api_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Akses ditolak: Header 'x-internal-key' tidak valid."
            )
    return True
