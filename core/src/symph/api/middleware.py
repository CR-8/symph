from __future__ import annotations

import time

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response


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


def setup_middleware(app: FastAPI) -> None:
    app.add_middleware(RequestTimingMiddleware)
