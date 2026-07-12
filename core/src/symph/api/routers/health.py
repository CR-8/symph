from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter
from sqlalchemy import text

from symph.database.session import db_manager

router = APIRouter(tags=["health"])

_start_time: float = time.time()


@router.get("/api/v1/admin/health")
async def health_check() -> dict[str, Any]:
    db_status = "unknown"
    try:
        async with db_manager.session_factory() as session:
            await session.execute(text("SELECT 1"))
            db_status = "ok"
    except Exception:
        db_status = "error"

    uptime_seconds = time.time() - _start_time

    return {
        "status": "ok" if db_status == "ok" else "degraded",
        "version": "0.1.0",
        "uptime_seconds": round(uptime_seconds),
        "components": {
            "database": db_status,
        },
    }
