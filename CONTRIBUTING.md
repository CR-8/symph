# Contributing to Symph

Thank you for your interest in contributing to Symph!  
This document provides guidelines and instructions for contributing.

## Code of Conduct

Please read and adhere to our [Code of Conduct](./CODE_OF_CONDUCT.md).

## Getting Started

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (Python package manager)
- Node.js 20+ (for mobile app development)
- pnpm (for mobile app dependencies)
- Git

### Setting Up

```bash
# Fork and clone
git clone https://github.com/symph/symph.git
cd symph

# Backend
cd core
uv sync
cd ..

# CLI
cd cli
uv sync
cd ..

# SDK
cd sdk
uv sync
cd ..

# Install pre-commit hooks
pre-commit install
```

### Development Workflow

1. Create a branch: `git checkout -b type/description`
2. Make your changes
3. Run lint: `uv run ruff check`
4. Run type check: `uv run mypy src/`
5. Run tests: `uv run pytest`
6. Commit using conventional commits
7. Push and open a pull request

## Project Structure

```
core/        — Backend server (FastAPI, SQLAlchemy, business logic)
cli/         — Command-line tool (Typer)
sdk/         — Python SDK (HTTP client)
apps/mobile/ — React Native / Expo mobile app
extensions/  — Official first-party extensions
plugins/     — Third-party plugins (community)
docs/        — Documentation
specs/       — Architecture specifications and ADRs
```

## Coding Standards

### Python

- **Python 3.12+** — use modern features (pattern matching, type hints)
- **Strict typing** — all functions must have type annotations
- **Async first** — prefer `async/await` for I/O operations
- **Composition over inheritance** — prefer protocols/interfaces
- **SOLID** — single responsibility, open/closed, Liskov, interface segregation, dependency inversion

### Linting and Formatting

Ruff enforces code style. Run before committing:

```bash
uv run ruff check .
uv run ruff format --check .
```

### Type Checking

```bash
uv run mypy src/
```

### Testing

```bash
uv run pytest
```

Write tests for every feature. Use pytest-asyncio for async tests.

## Architectural Rules

- **Core never imports extensions or plugins**
- **Extensions and plugins only use the stable Plugin API**
- **Modules communicate through events, never direct calls**
- **Feature flags gate experimental behavior**
- **All providers are interchangeable behind protocols**
- **CLI is a first-class product**

## Pull Request Process

1. Ensure your PR description clearly describes the change
2. Ensure all CI checks pass (lint, typecheck, test)
3. Ensure documentation is updated
4. Ensure you have added tests
5. Request review from the appropriate CODEOWNERS

## Commit Convention

We follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add audio transcoding with FFmpeg
fix: resolve race condition in library scanner
docs: update configuration reference
refactor: extract storage provider interface
test: add unit tests for media parser
chore: update dependencies
```

## License

By contributing, you agree that your contributions will be licensed under the
project's license (AGPL-3.0 for core, Apache 2.0 for SDK, MIT for extensions).

## Questions?

Open a [Discussion](https://github.com/symph/symph/discussions) or join our
[Discord](https://discord.gg/symph).
