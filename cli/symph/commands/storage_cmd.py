from __future__ import annotations

from typing import Any

import httpx
import typer
from rich.console import Console

from symph.config import read_config

app = typer.Typer(
    name="storage",
    help="Manage Symph storage tiers",
    no_args_is_help=True,
)

console = Console()


def _api(method: str, path: str, **kwargs: Any) -> dict[str, Any] | list[Any] | None:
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
def storage_list() -> None:
    data = _api("GET", "/api/v1/storage/info")
    if data is None:
        console.print("[yellow]Could not fetch storage info — is the server running?[/yellow]")
        return
    if isinstance(data, list):
        for tier in data:
            console.print(f"[cyan]Tier:[/cyan] {tier.get('name', '?')}  "
                          f"[green]Path:[/green] {tier.get('path', '?')}  "
                          f"[magenta]Free:[/magenta] {tier.get('free_space', '?')}")
    elif isinstance(data, dict):
        console.print(f"[cyan]Tier:[/cyan] {data.get('name', '?')}  "
                      f"[green]Path:[/green] {data.get('path', '?')}  "
                      f"[magenta]Free:[/magenta] {data.get('free_space', '?')}")
    else:
        console.print(data)


@app.command("add")
def storage_add(
    path: str = typer.Argument(..., help="Path to add as a storage location"),
) -> None:
    result = _api("POST", "/api/v1/storage/add", json={"path": path})
    if result is None:
        console.print(f"[yellow]Could not add storage path '{path}' — endpoint may not exist or server is unavailable.[/yellow]")
        return
    console.print(f"[green]Storage path added: {path}[/green]")


@app.command("migrate")
def storage_migrate(
    item_id: str = typer.Argument(..., help="ID of the item to migrate"),
    target_tier: str = typer.Argument(..., help="Target storage tier name"),
) -> None:
    result = _api("POST", "/api/v1/storage/migrate", json={"item_id": item_id, "target_tier": target_tier})
    if result is None:
        console.print("[yellow]Could not trigger migration — is the server running?[/yellow]")
        return
    console.print(f"[green]Migration triggered: {item_id} → {target_tier}[/green]")
