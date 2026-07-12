# CLI Reference

## Overview

The Symph CLI is the primary interface for managing your media server.  
It is designed to feel familiar to users of `git`, `docker`, `uv`, and `supabase`.

## Commands

| Command | Description |
|---------|-------------|
| `symph init` | Interactive setup wizard |
| `symph start` | Start the server |
| `symph stop` | Stop the server |
| `symph restart` | Restart the server |
| `symph status` | Show server status |
| `symph doctor` | System diagnostics |
| `symph config` | Configuration management |
| `symph library` | Library management |
| `symph storage` | Storage management |
| `symph plugins` | Plugin lifecycle |
| `symph user` | User management |
| `symph backup` | Create a backup |
| `symph restore` | Restore from backup |
| `symph update` | Self-update |
| `symph logs` | Tail server logs |

## Usage

### symph init

```bash
symph init
symph init --profile production
symph init --music /mnt/media/music
```

### symph doctor

```bash
symph doctor
```

### symph config

```bash
symph config get server.port
symph config set server.port 8080
symph config list
```

### symph plugins

```bash
symph plugins install storage-s3
symph plugins list
symph plugins remove storage-s3
```

### symph storage

```bash
symph storage add local --path /mnt/media --tier hdd
symph storage list
symph storage migrate --from local --to s3
```
