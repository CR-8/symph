from __future__ import annotations

import time

from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware as FastAPICORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from symph.config.settings import AuthConfig, CorsConfig, RateLimitConfig, SymphConfig


class RequestTimingMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        start = time.perf_counter()
        response: Response = await call_next(request)
        elapsed = time.perf_counter() - start
        response.headers["X-Request-Time-Ms"] = f"{elapsed * 1000:.2f}"
        return response


class CORSMiddleware:
    def __init__(self, app: Any, config: CorsConfig) -> None:
        self.app = FastAPICORSMiddleware(
            app,
            allow_origins=config.allow_origins,
            allow_methods=config.allow_methods,
            allow_headers=config.allow_headers,
            allow_credentials=True,
        )

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        await self.app(scope, receive, send)


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: Any, config: RateLimitConfig) -> None:
        super().__init__(app)
        self.max_requests = config.max_requests
        self.window_seconds = config.window_seconds
        self.requests: dict[str, list[float]] = {}

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        ip = request.client.host if request.client else "unknown"
        now = time.time()

        timestamps = self.requests.setdefault(ip, [])
        cutoff = now - self.window_seconds
        self.requests[ip] = [t for t in timestamps if t > cutoff]

        if len(self.requests[ip]) >= self.max_requests:
            return Response(status_code=429, content="Rate limit exceeded")

        self.requests[ip].append(now)
        return await call_next(request)


class AuthMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: Any, config: AuthConfig) -> None:
        super().__init__(app)
        self._config = config
        self._exempt_paths = [
            "/api/v1/auth/",
            "/api/v1/admin/health",
            "/docs",
            "/redoc",
            "/api/v1/openapi.json",
        ]

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if not self._config.enabled:
            return await call_next(request)

        path = request.url.path
        if any(path.startswith(exempt) for exempt in self._exempt_paths):
            return await call_next(request)

        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={
                    "error": {
                        "code": "authentication_error",
                        "message": "Authentication required",
                    }
                },
            )

        from symph.auth.service import AuthService

        cfg = request.app.state.config
        auth_service = AuthService(cfg)
        token = auth_header[len("Bearer "):]
        user_id = auth_service.get_current_user_id(token)
        if user_id is None:
            return JSONResponse(
                status_code=401,
                content={
                    "error": {
                        "code": "authentication_error",
                        "message": "Invalid or expired token",
                    }
                },
            )

        return await call_next(request)


def setup_middleware(app: FastAPI) -> None:
    cfg = SymphConfig()

    app.add_middleware(CORSMiddleware, config=cfg.cors)
    if cfg.rate_limit.enabled:
        app.add_middleware(RateLimitMiddleware, config=cfg.rate_limit)
    app.add_middleware(RequestTimingMiddleware)
