from __future__ import annotations

from typing import Any

import httpx
import typer
from rich.console import Console
from rich.table import Table

from symph.config import read_config

app = typer.Typer(
    name="user",
    help="Manage Symph users",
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
def user_list() -> None:
    data = _api("GET", "/api/v1/auth/users")
    if data is None or not isinstance(data, list):
        console.print("[yellow]No users found or server unavailable.[/yellow]")
        return
    table = Table(title="Users")
    table.add_column("ID", style="cyan")
    table.add_column("Username", style="green")
    table.add_column("Email", style="white")
    table.add_column("Admin", style="magenta")
    for u in data:
        table.add_row(
            str(u.get("id", "?")),
            str(u.get("username", "?")),
            str(u.get("email", "") or ""),
            "✓" if u.get("is_admin") else "✗",
        )
    console.print(table)


@app.command("create")
def user_create(
    username: str = typer.Argument(..., help="Username"),
    email: str = typer.Argument(..., help="Email address"),
) -> None:
    result = _api("POST", "/api/v1/auth/register", json={
        "username": username,
        "email": email,
        "password": "changeme123",
    })
    if result is None:
        console.print("[yellow]Could not create user — is the server running?[/yellow]")
        return
    console.print(f"[green]User created: {result.get('username', username)}[/green]")


@app.command("delete")
def user_delete(
    user_id: str = typer.Argument(..., help="ID of the user to delete"),
) -> None:
    result = _api("DELETE", f"/api/v1/auth/users/{user_id}")
    if result is None:
        console.print("[yellow]Could not delete user — is the server running?[/yellow]")
        return
    console.print(f"[green]User {user_id} deleted.[/green]")


@app.command("login")
def user_login(
    username: str = typer.Argument(..., help="Username to log in as"),
) -> None:
    console.print(
        "[yellow]Use the API to log in:[/yellow]\n"
        f"  POST /api/v1/auth/login  with {{\"username\": \"{username}\", \"password\": \"...\"}}"
    )
