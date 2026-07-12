# ADR-004: Event-Driven Architecture with Central Event Bus

**Status:** Accepted

## Context

In the initial architecture, modules communicated through direct imports and method calls. This created tight coupling: `PlaybackService` imported `AnalyticsService` directly, `MediaScanner` called `SearchService.reindex()` directly, etc. Adding a new feature required modifying existing modules.

## Alternatives Considered

1. **Direct calls (original)**: Simple, easy to trace. Tightly coupled. Adding a new subscriber requires modifying the publisher.
2. **Event bus (pub/sub)**: Loosely coupled. Publisher emits events without knowing who listens. New features = new subscribers.
3. **Dependency injection + interfaces**: Decoupled but still requires wiring. Good for compile-time guarantees. More ceremony for simple things.
4. **Message queue (RabbitMQ/Kafka)**: Overkill for a self-hosted personal media server. Adds operational complexity.
5. **Observer pattern**: Simple, but all observers must be registered at startup. Doesn't support dynamic plugin loading well.

## Decision

Use an **in-memory Event Bus** as the central communication mechanism. Modules communicate exclusively through events. Direct module-to-module imports are forbidden by linting rules.

## Tradeoffs

| Pro | Con |
|-----|-----|
| Zero coupling between modules | Cannot trace execution as easily (who handles PlaybackStarted?) |
| Adding a new feature = writing a new subscriber | Event schema versioning becomes critical |
| Plugins can subscribe to any event without modifying core | Performance overhead of serialization (negligible for in-memory) |
| Perfect for single-process deployment (no external broker) | |
| Events can be persisted for replay/debugging | |

## Consequences

- Every meaningful state change publishes an event
- Event handlers are registered in a central location (not scattered across modules)
- Event schemas are versioned (MediaItemAddedV1, MediaItemAddedV2)
- Always prefer async event handlers (non-blocking)
- Event bus is the first argument to every module constructor
- WebSocket relay subscribes to Event Bus and forwards to connected clients
- Events are logged for debugging (opt-in, no PII)

## Rejected Options

- **Message queue (RabbitMQ/Kafka)**: Rejected because it violates "no external deps for personal mode." Symph must run with `pip install symph` on a Raspberry Pi with zero infrastructure. A message queue adds operational burden with no benefit for single-server deployments.
- **Direct calls**: Rejected because adding a default analytics plugin would require modifying `PlaybackService.start_playback()`. This is not extensible.
