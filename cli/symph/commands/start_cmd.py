from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import httpx
import typer
from rich.console import Console
from rich.panel import Panel

from symph.config import get_config_path, read_config

console = Console()


def _wait_for_server(url: str, timeout: int = 15) -> bool:
    import time
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(url, timeout=2)
            if r.is_success:
                return True
        except httpx.ConnectError:
            pass
        time.sleep(0.5)
    return False


def start(
    host: str | None = typer.Option(None, help="Bind host (overrides config)"),
    port: int | None = typer.Option(None, help="Bind port (overrides config)"),
    reload: bool = typer.Option(False, help="Enable auto-reload"),
) -> None:
    config_path = get_config_path()
    if not config_path.is_file():
        console.print("[red]No config file found. Run [cyan]symph init[/cyan] first.[/red]")
        raise typer.Exit(1)

    cfg = read_config()
    server_cfg = cfg.get("server", {})
    effective_host = host or server_cfg.get("host", "127.0.0.1")
    effective_port = port or server_cfg.get("port", 8000)

    console.print(Panel.fit(
        f"[bold blue]Symph[/bold blue] — starting server\n"
        f"[dim]http://{effective_host}:{effective_port}[/dim]",
    ))

    core_dir = Path(__file__).resolve().parent.parent.parent.parent / "core"
    sys.path.insert(0, str(core_dir / "src"))

    cmd = [
        sys.executable, "-m", "uvicorn",
        "symph.api.app:create_app",
        "--host", str(effective_host),
        "--port", str(effective_port),
        "--factory",
    ]
    if reload:
        cmd.append("--reload")

    console.print(f"[dim]Starting: {' '.join(cmd)}[/dim]")

    proc = subprocess.Popen(cmd, cwd=core_dir / "src")
    try:
        health_url = f"http://{effective_host}:{effective_port}/api/v1/admin/health"
        if _wait_for_server(health_url):
            console.print(f"[green]Server is ready at http://{effective_host}:{effective_port}[/green]")
            console.print(f"[dim]API docs: http://{effective_host}:{effective_port}/docs[/dim]")
        else:
            console.print("[yellow]Server started but health check timed out[/yellow]")
        proc.wait()
    except KeyboardInterrupt:
        console.print("\n[yellow]Shutting down...[/yellow]")
        proc.terminate()
        proc.wait()
        console.print("[green]Server stopped.[/green]")
