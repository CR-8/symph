from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from symph.auth.deps import CurrentUser, get_current_user
from symph.database.session import db_manager
from symph.schemas.common import paginate
from symph.schemas.plugin import PluginCreate, PluginResponse, PluginUpdate
from symph.services.plugin_service import PluginService

router = APIRouter(prefix="/api/v1/plugins", tags=["plugins"])


@router.get("")
async def list_plugins(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    _user: CurrentUser = Depends(get_current_user),
) -> dict[str, Any]:
    skip = (page - 1) * page_size
    async with db_manager.session_factory() as session:
        svc = PluginService(session)
        items, total = await svc.list_all(skip=skip, limit=page_size, sort_by="name")
        return paginate(
            [PluginResponse.model_validate(p) for p in items],
            total, page, page_size,
        ).model_dump()


@router.post("", status_code=201)
async def install_plugin(
    body: PluginCreate,
    _user: CurrentUser = Depends(get_current_user),
) -> PluginResponse:
    async with db_manager.session_factory() as session:
        svc = PluginService(session)
        data = body.model_dump()
        plugin = await svc.create_plugin(**data)
        return PluginResponse.model_validate(plugin)


@router.get("/{plugin_name}")
async def get_plugin(
    plugin_name: str,
    _user: CurrentUser = Depends(get_current_user),
) -> PluginResponse:
    async with db_manager.session_factory() as session:
        svc = PluginService(session)
        plugin = await svc.get_by_name(plugin_name)
        return PluginResponse.model_validate(plugin)


@router.put("/{plugin_name}")
async def update_plugin(
    plugin_name: str,
    body: PluginUpdate,
    _user: CurrentUser = Depends(get_current_user),
) -> PluginResponse:
    async with db_manager.session_factory() as session:
        svc = PluginService(session)
        data = body.model_dump(exclude_none=True)
        if "enabled" in data:
            plugin = await svc.set_enabled(plugin_name, data["enabled"])
        elif "config" in data:
            plugin = await svc.update_config(plugin_name, data)
        else:
            plugin = await svc.get_by_name(plugin_name)
        return PluginResponse.model_validate(plugin)


@router.delete("/{plugin_name}", status_code=204)
async def uninstall_plugin(
    plugin_name: str,
    _user: CurrentUser = Depends(get_current_user),
) -> None:
    async with db_manager.session_factory() as session:
        svc = PluginService(session)
        plugin = await svc.get_by_name(plugin_name)
        await svc.delete(plugin.id)


@router.put("/{plugin_name}/enable")
async def enable_plugin(
    plugin_name: str,
    _user: CurrentUser = Depends(get_current_user),
) -> PluginResponse:
    async with db_manager.session_factory() as session:
        svc = PluginService(session)
        plugin = await svc.set_enabled(plugin_name, True)
        return PluginResponse.model_validate(plugin)


@router.put("/{plugin_name}/disable")
async def disable_plugin(
    plugin_name: str,
    _user: CurrentUser = Depends(get_current_user),
) -> PluginResponse:
    async with db_manager.session_factory() as session:
        svc = PluginService(session)
        plugin = await svc.set_enabled(plugin_name, False)
        return PluginResponse.model_validate(plugin)
