# ADR-013: CLI-First Installation (pipx/uv over Docker)

**Status:** Accepted

## Context

The dominant self-hosted media servers (Navidrome, Jellyfin, Funkwhale) all recommend Docker as the primary installation method. This is a barrier for:
- Users without Docker installed
- Users on resource-constrained devices (Raspberry Pi)
- Users who want a simple `apt install` or `pip install` experience

Symph targets these users first. Docker should be optional, not required.

## Alternatives Considered

1. **Docker-first (competitors' model)**: Single command, works everywhere. Requires Docker daemon. Heavy on small devices. Obscures configuration.
2. **CLI-first** with `pipx`/`uv`/curl: Install with `pipx install symph`, configure with `symph init`, start with `symph start`. Minimal deps (Python 3.12+).
3. **Binary distribution (Navidrome model)**: Single Go binary. Best UX. Requires Go compilation toolchain or complex CI cross-compilation. Not possible with Python without bundling.
4. **apt/homebrew/choco**: Platform-specific. High maintenance burden for maintainers.

## Decision

Primary installation is **CLI-first**:

```bash
pipx install symph
symph init        # interactive setup
symph doctor      # verify system readiness
symph start       # start the server
```

Docker is documented as an **optional deployment method** for users who prefer containerized workflows.

## Tradeoffs

| Pro | Con |
|-----|-----|
| `pipx install symph` is one line | Requires Python 3.12+ to be installed |
| No Docker daemon needed | Python packaging has edge cases (platform-specific wheels) |
| CLI is always available for management | Cannot run on systems without Python |
| Natural integration with systemd/launchd | |
| `symph doctor` can verify all dependencies | |

## Consequences

- CLI is distributed as a Python package on PyPI (`symph`)
- CLI uses `typer` (click-based, intuitive subcommands)
- `symph init` is an interactive wizard (library path, auth mode, storage config)
- `symph doctor` checks Python version, FFmpeg availability, disk space, database connectivity
- `symph start` manages the server process (daemonization, PID file, log management)
- Docker image is built from the same PyPI package (`pip install symph` in the Dockerfile)
- Future: consider `pipx`-style isolated install as default recommendation
- Future: consider standalone binary via PyInstaller/Nuitka for users without Python

## Rejected Options

- **Docker-first**: Rejected because it creates a barrier for the primary target audience (individual users self-hosting on existing hardware). Symph should feel like `create-next-app` or `uv tool install`, not like a Docker compose tutorial.
- **Binary distribution**: Rejected because Python cannot produce a true single binary without bundling an entire runtime (PyInstaller images are 50MB+). The Python runtime requirement is a tradeoff we accept.
- **apt/homebrew/choco**: Rejected because maintaining packages for 3+ platform managers is unsustainable for a small team. PyPI is the universal Python package distribution channel.
