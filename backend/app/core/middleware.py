import time
from collections import defaultdict

from fastapi import Request, Response, status
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import get_settings

settings = get_settings()

# Simple in-memory rate limiter (use Redis in production)
_request_counts: dict[str, list[float]] = defaultdict(list)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple token-bucket rate limiter per IP address."""

    def __init__(self, app, calls_per_minute: int = 60):
        super().__init__(app)
        self.calls_per_minute = calls_per_minute
        self.window = 60.0  # seconds

    async def dispatch(self, request: Request, call_next) -> Response:
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()

        # Clean up old requests outside the window
        _request_counts[client_ip] = [
            ts for ts in _request_counts[client_ip] if now - ts < self.window
        ]

        if len(_request_counts[client_ip]) >= self.calls_per_minute:
            return Response(
                content='{"detail":"Rate limit exceeded"}',
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                media_type="application/json",
            )

        _request_counts[client_ip].append(now)
        return await call_next(request)
