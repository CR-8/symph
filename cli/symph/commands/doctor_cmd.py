from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import httpx
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from symph.config import get_config_path, read_config

console = Console()


def _check_python() -> tuple[bool, str]:
    version = sys.version
    major, minor = sys.version_info[:2]
    ok = (major, minor) >= (3, 12)
    return ok, f"{version}" if ok else f"{version} (need 3.12+)" if not ok else version


def _check_ffmpeg() -> tuple[bool, str]:
    path = shutil.which("ffmpeg")
    if path is None:
        return False, "not found"
    try:
        result = subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True, text=True, timeout=5,
        )
        first_line = result.stdout.split("\n")[0] if result.stdout else "found"
        return True, first_line
    except FileNotFoundError:
        return False, "not found"


def _check_data_dir() -> tuple[bool, str]:
    data_dir = Path.home() / ".symph"
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        return True, str(data_dir)
    except OSError as e:
        return False, str(e)


def _check_disk_space(path: Path) -> tuple[bool, str]:
    try:
        usage = shutil.disk_usage(path)
        free_gb = usage.free / (1024 ** 3)
        ok = free_gb > 1.0
        return ok, f"{free_gb:.1f} GB free"
    except OSError:
        return False, "unknown"


def _check_server_alive(host: str, port: int) -> tuple[bool, str]:
    try:
        r = httpx.get(f"http://{host}:{port}/api/v1/admin/health", timeout=3)
        if r.is_success:
            return True, f"running (v{r.json().get('version', '?')})"
        return False, f"responded with {r.status_code}"
    except httpx.ConnectError:
        return False, "not running"
    except httpx.TimeoutException:
        return False, "timed out"


def doctor() -> None:
    console.print(Panel.fit("[bold blue]Symph Doctor[/bold blue]"))

    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column("Check", style="bold", width=16)
    table.add_column("Status", width=10)
    table.add_column("Detail")

    python_ok, python_info = _check_python()
    table.add_row(
        "Python",
        "[green]OK[/green]" if python_ok else "[red]FAIL[/red]",
        python_info,
    )

    ffmpeg_ok, ffmpeg_info = _check_ffmpeg()
    table.add_row(
        "FFmpeg",
        "[green]OK[/green]" if ffmpeg_ok else "[yellow]WARN[/yellow]",
        ffmpeg_info,
    )

    data_ok, data_info = _check_data_dir()
    table.add_row(
        "Data dir",
        "[green]OK[/green]" if data_ok else "[red]FAIL[/red]",
        data_info,
    )

    config_path = get_config_path()
    config_ok = config_path.is_file()
    table.add_row(
        "Config file",
        "[green]OK[/green]" if config_ok else "[red]MISSING[/red]",
        str(config_path) if config_ok else "not found (run [cyan]symph init[/cyan])",
    )

    if config_ok:
        cfg = read_config()
        lib_path = Path(cfg.get("storage", {}).get("library_path", "~/media")).expanduser()
        lib_ok = lib_path.is_dir()
        table.add_row(
            "Library path",
            "[green]OK[/green]" if lib_ok else "[yellow]WARN[/yellow]",
            str(lib_path) if lib_ok else f"{lib_path} (not found)",
        )

        space_ok, space_info = _check_disk_space(lib_path if lib_ok else Path.home())
        table.add_row(
            "Disk space",
            "[green]OK[/green]" if space_ok else "[red]LOW[/red]",
            space_info,
        )

        host = cfg.get("server", {}).get("host", "127.0.0.1")
        port = cfg.get("server", {}).get("port", 8000)
        alive_ok, alive_info = _check_server_alive(host, port)
        table.add_row(
            "Server",
            "[green]OK[/green]" if alive_ok else "[yellow]STOPPED[/yellow]",
            alive_info,
        )

    console.print(table)
