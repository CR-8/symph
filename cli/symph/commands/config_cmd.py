from __future__ import annotations

from typing import Any

import typer
from rich.console import Console
from rich.pretty import pprint

from symph.config import get_config_path, read_config, write_config

config_app = typer.Typer(
    name="config",
    help="Manage Symph configuration",
    no_args_is_help=True,
)

console = Console()


def _deep_get(d: dict[str, Any], key: str) -> Any:
    parts = key.split(".")
    current: Any = d
    for part in parts:
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None
    return current


def _deep_set(d: dict[str, Any], key: str, value: Any) -> None:
    parts = key.split(".")
    current = d
    for part in parts[:-1]:
        if part not in current:
            current[part] = {}
        current = current[part]
    current[parts[-1]] = value


@config_app.command("get")
def config_get(
    key: str = typer.Argument(..., help="Config key (dot-separated, e.g. server.port)"),
) -> None:
    cfg = read_config()
    value = _deep_get(cfg, key)
    if value is None:
        console.print(f"[red]Key '{key}' not found[/red]")
        raise typer.Exit(1)
    pprint(value)


@config_app.command("set")
def config_set(
    key: str = typer.Argument(..., help="Config key (dot-separated, e.g. server.port)"),
    value: str = typer.Argument(..., help="Value to set"),
) -> None:
    config_path = get_config_path()
    if not config_path.is_file():
        console.print("[red]No config file found. Run [cyan]symph init[/cyan] first.[/red]")
        raise typer.Exit(1)

    cfg = read_config()

    parsed_value: Any = value
    if value.lower() in ("true", "false"):
        parsed_value = value.lower() == "true"
    else:
        try:
            parsed_value = int(value)
        except ValueError:
            try:
                parsed_value = float(value)
            except ValueError:
                parsed_value = value

    _deep_set(cfg, key, parsed_value)
    write_config(cfg)

    console.print(f"[green]Set {key} = {parsed_value!r}[/green]")


@config_app.command("list")
def config_list() -> None:
    cfg = read_config()
    pprint(cfg)
