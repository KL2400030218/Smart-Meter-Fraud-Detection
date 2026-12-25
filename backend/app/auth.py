"""
auth.py
-------
API key guard for mutating endpoints.
When API_KEY is configured, callers must supply a matching X-API-Key header.
In production (ENVIRONMENT=production), an empty API_KEY fails closed so
mutating routes are never accidentally left open.
"""
import hmac
import threading
import time
from collections import defaultdict, deque
from fastapi import Header, HTTPException, Request

from app.config import settings

_RATE_LOCK = threading.Lock()
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


def require_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")) -> None:
    configured = settings.api_key.strip()
    if configured:
        if not x_api_key or not hmac.compare_digest(x_api_key, configured):
            raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key")
        return

    if settings.environment.strip().lower() == "production":
        raise HTTPException(
            status_code=503,
            detail="Server misconfiguration: API_KEY must be configured in production.",
        )


def require_demo_or_api_key(
    request: Request,
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    """Allow interactive demo endpoints (predict, record-on-chain) either via
    valid admin X-API-Key OR, when PUBLIC_DEMO_MODE=true, via per-IP rate
    limiting without distributing any shared admin secret to visitors."""
    configured = settings.api_key.strip()
    if configured and x_api_key and hmac.compare_digest(x_api_key, configured):
        return

    if settings.public_demo_mode:
        client_ip = (request.client.host if request.client else None) or "unknown"
        now = time.monotonic()
        window_start = now - 60.0
        with _RATE_LOCK:
            bucket = _RATE_BUCKETS[client_ip]
            while bucket and bucket[0] < window_start:
                bucket.popleft()
            if len(bucket) >= settings.demo_rate_limit_per_min:
                raise HTTPException(
                    status_code=429,
                    detail="Public demo rate limit exceeded. Please wait a minute and retry.",
                )
            bucket.append(now)
        return

    require_api_key(x_api_key=x_api_key)
