# ADR-007: Abstract Worker Backend (Not Tied to Celery)

**Status:** Accepted

## Context

Symph needs background workers for library scanning, transcoding, cache cleanup, and (eventually) AI inference. Celery is the de-facto Python worker framework, but it requires Redis (or RabbitMQ), which adds operational complexity. For personal deployments, we want zero external dependencies.

## Alternatives Considered

1. **Celery only**: Production-ready, battle-tested. Requires Redis or RabbitMQ. Overkill for personal deployments.
2. **Dramatiq**: Lighter than Celery, still requires Redis. Smaller community.
3. **RQ (Redis Queue)**: Simple, Redis-only. Better than Celery for simplicity but still requires Redis.
4. **ThreadPoolExecutor (stdlib)**: Zero deps. No persistence across restarts. No inter-process communication. Perfect for personal mode.
5. **Abstract backend with multiple implementations**: Code against `ITaskQueue`/`IWorkerBackend`. Swap implementations based on configuration.

## Decision

Define **abstract interfaces** (`ITaskQueue`, `IWorkerBackend`) and provide **two implementations**:

- `ThreadPoolBackend` — default for personal deployments. Zero external deps. Tasks run in-process.
- `CeleryBackend` — production deployments. Requires Redis. Full task persistence, prioritization, distributed workers.

## Tradeoffs

| Pro | Con |
|-----|-----|
| Personal mode: `pip install symph && symph start` works | ThreadPoolBackend loses tasks on restart (acceptable for personal) |
| Production mode: Celery provides persistence, routing, monitoring | Two backends to test and maintain |
| New backends (Dramatiq, RQ) can be added without core changes | Some features (cron scheduling, task chains) only in Celery |
| Feature flags can gate task types regardless of backend | |

## Consequences

- Default configuration: `[workers] backend = "threadpool"`
- ThreadPoolBackend runs tasks in an `asyncio`-compatible thread pool
- CeleryBackend is activated when `[workers.broker] url` is configured
- All task handlers are registered in one place (not scattered across modules)
- Tasks carry a `feature_flag` field — the backend checks the flag before executing
- Core tests use ThreadPoolBackend (no Redis needed in CI)
- Migration from threadpool to Celery is a config change, not a code change

## Rejected Options

- **Celery-only**: Rejected because it requires Redis, which breaks `pip install symph` simplicity. We want the personal experience to rival Navidrome's single-binary simplicity.
- **ThreadPool-only**: Rejected because it cannot support multi-process or multi-server deployments needed for family/enterprise use.
