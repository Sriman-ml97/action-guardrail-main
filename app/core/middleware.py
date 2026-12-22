import logging
import time
import uuid
from collections import defaultdict

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.logging import set_request_context

logger = logging.getLogger("action-guardrails")


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: ASGIApp) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id
        set_request_context(request_id)

        start = time.time()
        response = await call_next(request)
        elapsed_ms = round((time.time() - start) * 1000)

        response.headers["X-Request-ID"] = request_id

        user = getattr(request.state, "user", None)
        username = getattr(user, "username", None) if user else None

        extra = {
            "request_id": request_id,
            "endpoint": request.url.path,
            "method": request.method,
            "latency": elapsed_ms,
        }

        if username:
            extra["user"] = username

        decision = getattr(request.state, "decision", None)
        if decision:
            extra["decision"] = decision

        execution_status = getattr(request.state, "execution_status", None)
        if execution_status:
            extra["execution_status"] = execution_status

        status_code = response.status_code
        extra["status_code"] = status_code

        if status_code >= 400:
            logger.warning("Request resulted in error", extra=extra)
        else:
            logger.info("Request processed", extra=extra)
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, max_requests: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, list[float]] = {}

    def _cleanup(self, now: float) -> None:
        cutoff = now - self.window_seconds
        expired = [k for k, v in self._requests.items() if v and v[-1] < cutoff]
        for k in expired:
            del self._requests[k]

    async def dispatch(self, request: Request, call_next: ASGIApp) -> Response:
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()

        record = self._requests.get(client_ip)
        if record is None:
            self._requests[client_ip] = [now]
        else:
            cutoff = now - self.window_seconds
            recent = [t for t in record if t > cutoff]
            if len(recent) >= self.max_requests:
                logger.warning("Rate limit exceeded for %s", client_ip, extra={"request_id": getattr(request.state, "request_id", "unknown")})
                from fastapi.responses import JSONResponse
                return JSONResponse(
                    status_code=429,
                    content={"error": "rate_limit_exceeded", "message": "Too many requests"},
                    headers={"Retry-After": str(self.window_seconds)},
                )
            recent.append(now)
            self._requests[client_ip] = recent

        self._cleanup(now)
        response = await call_next(request)
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: ASGIApp) -> Response:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "0"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        return response
