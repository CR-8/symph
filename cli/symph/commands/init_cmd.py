from __future__ import annotations

import tomli_w
import typer
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt

from symph.config import (
    get_config_path,
)

console = Console()

PROFILES = ["personal", "development", "testing", "production", "enterprise"]
AUTH_MODES = ["none", "jwt"]
DATABASES = [
    ("SQLite (recommended for personal use)", "sqlite+aiosqlite:///{data_dir}/symph.db"),
    ("PostgreSQL (for production)", "postgresql+asyncpg://user:pass@localhost:5432/symph"),
]
STORAGE_BACKENDS = [
    ("Local filesystem", "local"),
]


def _print_banner() -> None:
    console.print(
        Panel.fit(
            "[bold blue]Symph[/bold blue] — Self-hosted AI-powered media platform\n"
            "[dim]Interactive setup wizard[/dim]",
        )
    )


def init(
    profile: str = typer.Option("personal", help="Configuration profile"),
    music_dir: str = typer.Option(None, help="Path to media library"),
    port: int = typer.Option(8000, help="Server port"),
) -> None:
    _print_banner()

    config_path = get_config_path()
    if config_path.exists():
        overwrite = Confirm.ask(
            f"[yellow]Config file already exists at {config_path}[/yellow]\n"
            "Overwrite?",
            default=False,
        )
        if not overwrite:
            console.print("[red]Aborted.[/red]")
            raise typer.Exit(1)

    console.print("\n[bold]Profile[/bold]")
    console.print("Select a configuration profile:")
    for i, p in enumerate(PROFILES, 1):
        console.print(f"  {i}. {p}")

    selected = Prompt.ask(
        "Profile",
        default=profile or "personal",
    )
    if selected.isdigit():
        idx = int(selected) - 1
        selected = PROFILES[idx] if 0 <= idx < len(PROFILES) else "personal"

    console.print("\n[bold]Media Library[/bold]")
    library_path = Prompt.ask(
        "Path to your media files",
        default=music_dir or "~/media",
    )

    console.print("\n[bold]Database[/bold]")
    for i, (label, _) in enumerate(DATABASES, 1):
        console.print(f"  {i}. {label}")
    db_selection = Prompt.ask("Database backend", default="1")
    if db_selection.isdigit():
        idx = int(db_selection) - 1
        _, db_url = DATABASES[idx] if 0 <= idx < len(DATABASES) else DATABASES[0]
    else:
        _, db_url = DATABASES[0]

    console.print("\n[bold]Authentication[/bold]")
    auth_mode = Prompt.ask("Auth mode", default="none")

    console.print("\n[bold]Storage[/bold]")
    for i, (label, _) in enumerate(STORAGE_BACKENDS, 1):
        console.print(f"  {i}. {label}")
    Prompt.ask("Storage backend", default="1")
    storage_provider = "local"

    config = {
        "profile": {"name": selected},
        "server": {
            "host": "127.0.0.1",
            "port": port,
        },
        "storage": {
            "provider": storage_provider,
            "library_path": library_path,
        },
        "database": {
            "url": db_url,
        },
        "auth": {
            "mode": auth_mode,
        },
    }

    config_path.parent.mkdir(parents=True, exist_ok=True)
    with config_path.open("wb") as f:
        tomli_w.dump(config, f)

    console.print(f"\n[green]Config written to {config_path}[/green]")
    console.print("\n[bold]Next steps:[/bold]")
    console.print("  [cyan]symph doctor[/cyan]  — verify system readiness")
    console.print("  [cyan]symph start[/cyan]   — launch the server")
