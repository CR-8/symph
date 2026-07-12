from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from symph.api.errors import (
    SymphError,
    symph_error_handler,
    unhandled_error_handler,
    validation_error_handler,
)
from symph.api.middleware import setup_middleware
from symph.api.routers.health import router as health_router
from symph.api.routers.auth import router as auth_router
from symph.api.routers.libraries import router as libraries_router
from symph.api.routers.items import router as items_router
from symph.api.routers.artists import router as artists_router
from symph.api.routers.albums import router as albums_router
from symph.api.routers.playlists import router as playlists_router
from symph.api.routers.favorites import router as favorites_router
from symph.api.routers.ratings import router as ratings_router
from symph.api.routers.playback import router as playback_router
from symph.api.routers.search import router as search_router
from symph.api.routers.streaming import router as streaming_router
from symph.api.routers.events import router as events_router
from symph.api.routers.plugins import router as plugins_router
from symph.api.routers.storage import router as storage_router
from symph.config.loader import load_config
from symph.events.bus import event_bus_manager
from symph.workers.backends.threadpool import ThreadPoolBackend
from symph.workers.tasks import BUILTIN_TASK_HANDLERS
from symph.config.settings import SymphConfig
from symph.database.session import db_manager
from symph.logging import setup_logging


def create_app(cfg: SymphConfig | None = None) -> FastAPI:
    if cfg is None:
        cfg = load_config()

    setup_logging(cfg)

    db_manager.initialize(cfg)
    event_bus_manager.initialize(history_size=cfg.events.history_size)

    worker_backend = ThreadPoolBackend(max_workers=cfg.workers.concurrency)
    for task_type, handler in BUILTIN_TASK_HANDLERS.items():
        worker_backend.register_handler(task_type, handler)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.config = cfg
        app.state.worker_backend = worker_backend
        await worker_backend.start(concurrency=cfg.workers.concurrency)
        yield
        await worker_backend.stop(graceful=True)
        await event_bus_manager.close()
        await db_manager.close()

    app = FastAPI(
        title="Symph",
        description="Self-hosted AI-powered media platform",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/api/v1/openapi.json",
        lifespan=lifespan,
    )

    app.state.config = cfg

    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(libraries_router)
    app.include_router(items_router)
    app.include_router(artists_router)
    app.include_router(albums_router)
    app.include_router(playlists_router)
    app.include_router(favorites_router)
    app.include_router(ratings_router)
    app.include_router(playback_router)
    app.include_router(search_router)
    app.include_router(streaming_router)
    app.include_router(events_router)
    app.include_router(plugins_router)
    app.include_router(storage_router)

    setup_middleware(app)

    if cfg.auth.enabled:
        from symph.api.middleware import AuthMiddleware

        app.add_middleware(AuthMiddleware, config=cfg.auth)

    setup_error_handlers(app)

    return app


def setup_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(SymphError, symph_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, validation_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, unhandled_error_handler)
