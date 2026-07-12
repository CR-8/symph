from __future__ import annotations

import asyncio
from typing import Any

import httpx
import typer
from rich.console import Console
from rich.table import Table

from symph.client import SymphClient
from symph.config import read_config

app = typer.Typer(
    name="plugin",
    help="Manage Symph plugins",
    no_args_is_help=True,
)

console = Console()


def _get_client() -> SymphClient | None:
    try:
        return SymphClient()
    except Exception:
        return None


def _sync_api(method: str, path: str, **kwargs: Any) -> dict[str, Any] | list[Any] | None:
    cfg = read_config()
    host = cfg.get("server", {}).get("host", "127.0.0.1")
    port = cfg.get("server", {}).get("port", 8000)
    base_url = f"http://{host}:{port}"
    try:
        with httpx.Client(base_url=base_url, timeout=10) as client:
            r = client.request(method, path, **kwargs)
            r.raise_for_status()
            if r.content:
                return r.json()
            return None
    except Exception:
        return None


@app.command("list")
def plugin_list() -> None:
    data = _sync_api("GET", "/api/v1/plugins")
    if data is None or not isinstance(data, list):
        console.print("[yellow]No plugins found or server unavailable.[/yellow]")
        return
    table = Table(title="Installed Plugins")
    table.add_column("ID", style="cyan")
    table.add_column("Version", style="green")
    table.add_column("Enabled", style="magenta")
    table.add_column("Capabilities", style="white")
    for p in data:
        caps = ", ".join(p.get("capabilities", [])) or "—"
        table.add_row(
            str(p.get("id", "?")),
            str(p.get("version", "?")),
            "✓" if p.get("enabled") else "✗",
            caps,
        )
    console.print(table)


@app.command("install")
def plugin_install(
    path: str = typer.Argument(..., help="Path to the plugin package"),
) -> None:
    result = _sync_api("POST", "/api/v1/plugins/install", json={"path": path})
    if result is None:
        console.print("[yellow]Could not install plugin — is the server running?[/yellow]")
        return
    console.print(f"[green]Plugin installed: {result.get('id', path)}[/green]")


@app.command("remove")
def plugin_remove(
    plugin_id: str = typer.Argument(..., help="ID of the plugin to remove"),
) -> None:
    result = _sync_api("DELETE", f"/api/v1/plugins/{plugin_id}")
    if result is None:
        console.print("[yellow]Could not remove plugin — is the server running?[/yellow]")
        return
    console.print(f"[green]Plugin {plugin_id} removed.[/green]")


@app.command("enable")
def plugin_enable(
    plugin_id: str = typer.Argument(..., help="ID of the plugin to enable"),
) -> None:
    result = _sync_api("POST", f"/api/v1/plugins/{plugin_id}/enable")
    if result is None:
        console.print("[yellow]Could not enable plugin — is the server running?[/yellow]")
        return
    console.print(f"[green]Plugin {plugin_id} enabled.[/green]")


@app.command("disable")
def plugin_disable(
    plugin_id: str = typer.Argument(..., help="ID of the plugin to disable"),
) -> None:
    result = _sync_api("POST", f"/api/v1/plugins/{plugin_id}/disable")
    if result is None:
        console.print("[yellow]Could not disable plugin — is the server running?[/yellow]")
        return
    console.print(f"[green]Plugin {plugin_id} disabled.[/green]")
