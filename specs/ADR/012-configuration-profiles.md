# ADR-012: Configuration Profiles

**Status:** Accepted

## Context

Symph runs in vastly different environments: a developer's laptop (with reload, debug logging, test database), a personal Raspberry Pi (minimal, SQLite, no auth), a family NAS (PostgreSQL, JWT auth, SMB storage), and an enterprise deployment (OIDC, LDAP, Celery, monitoring).

A single configuration file cannot serve all these use cases. Users need a way to switch configurations without editing files by hand.

## Alternatives Considered

1. **Single config file**: Simple. Users edit `symph.toml`. Everything in one place. Doesn't scale across environments.
2. **Environment variables only**: 12-factor app style. Works for cloud deployments. Tedious for personal use.
3. **Profiles**: Base config + profile-specific overrides. `symph.toml` (shared) + `symph.personal.toml` (profile).
4. **Multi-file include**: `symph.toml` with `!include` directives. Flexible. Complex to implement.

## Decision

Use a **profile-based layered configuration**:

1. **Defaults** (compiled into the binary)
2. **Base config** (`symph.toml`)
3. **Profile config** (`symph.{profile}.toml`)
4. **Environment variables** (`SYMPH_*`)
5. **Runtime overrides** (API calls)

## Built-in Profiles

| Profile | Purpose | Default Auth | Default Workers |
|---------|---------|--------------|-----------------|
| `personal` | Single-user on local machine | none | threadpool |
| `development` | Developer environment | none | threadpool |
| `testing` | CI and test runs | none | threadpool |
| `production` | Multi-user server | jwt | celery |
| `enterprise` | Organization deployment | oidc | celery |

## Tradeoffs

| Pro | Con |
|-----|-----|
| `symph init` generates the right profile | Profile system adds complexity to config loading |
| Users switch profiles with `SYMPH_PROFILE=production` | Profile override semantics must be documented |
| CI uses `testing` profile (in-memory DB, no external deps) | Some users will ignore profiles and edit the base config |
| Profiles ship as templates with the package | |

## Consequences

- Default profile is `personal` (zero config, zero auth, zero external deps)
- Profile is set via `SYMPH_PROFILE` env var or `[server] profile` in config
- Profile files follow `symph.{profile}.toml` naming convention
- `symph init --profile production` generates the right files
- Profile templates live in `core/symph/config/profiles/`
- `symph doctor` reports the active profile
- Profiles are composable: future `symph.personal.s3.toml` for personal + S3 override

## Rejected Options

- **Single config file**: Rejected because it puts the burden on users to maintain correct configuration for each environment. A developer who enables OIDC in their personal config shouldn't accidentally commit it.
- **Environment variables only**: Rejected because 30+ configuration values as env vars is tedious for personal use. Profile-based TOML files are human-friendly.
