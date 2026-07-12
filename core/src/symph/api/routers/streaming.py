from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Path as FPath, Query, Request
from starlette.responses import FileResponse, Response

from symph.auth.deps import CurrentUser, get_optional_user
from symph.database.session import db_manager
from symph.streaming.service import StreamingService
from symph.streaming.range import parse_range_header, is_range_not_satisfiable

router = APIRouter(prefix="/api/v1/items", tags=["streaming"])


@router.get("/{item_id}/stream")
async def stream_item(
    request: Request,
    item_id: uuid.UUID = FPath(...),
    format: str | None = Query(default=None, description="Target format (mp3, opus)"),
    _user: CurrentUser = Depends(get_optional_user),
) -> Response:
    async with db_manager.session_factory() as session:
        svc = StreamingService(session, request.app.state.config)
        result = await svc.resolve_stream(item_id, target_format=format)

    file_path = Path(result.file_path)
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="File not found")

    file_size = file_path.stat().st_size

    range_header = request.headers.get("range")
    if range_header:
        ranges = parse_range_header(range_header, file_size)
        if is_range_not_satisfiable(ranges):
            raise HTTPException(status_code=416)

    return FileResponse(
        path=file_path,
        media_type=result.mime_type,
        filename=file_path.name,
        content_disposition_type="inline",
    )


@router.get("/{item_id}/download")
async def download_item(
    request: Request,
    item_id: uuid.UUID = FPath(...),
    _user: CurrentUser = Depends(get_optional_user),
) -> Response:
    async with db_manager.session_factory() as session:
        svc = StreamingService(session, request.app.state.config)
        result = await svc.resolve_download(item_id)

    file_path = Path(result.file_path)
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        path=file_path,
        media_type=result.mime_type,
        filename=file_path.name,
        content_disposition_type="attachment",
    )
