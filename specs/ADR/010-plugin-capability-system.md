# ADR-010: Capability-Based Plugin System

**Status:** Accepted

## Context

Symph's plugin system needs to support a wide range of extension points: storage providers, auth providers, metadata providers, AI providers, CLI commands, event handlers, UI extensions, and more. A generic "hook" system (like WordPress) lacks structure. A strict event-only system misses the need for synchronous provider lookup (e.g., "give me a storage provider that can write this file").

## Alternatives Considered

1. **Generic hooks system**: Plugins register named hooks. Core calls hooks by name. Flexible. No type safety. Hard to discover available hooks.
2. **Event-only**: Plugins subscribe to events. Good for side effects (scrobble on playback). Bad for synchronous provider needs (get me a storage provider).
3. **Capability-based**: Plugins declare what capabilities they provide. Core queries by capability. Each capability has a typed interface.
4. **Dependency injection container**: Plugins register implementations in a DI container. Over-engineered for Python. Hides registration logic.

## Decision

Use a **Capability-based system**. Each plugin declares one or more capabilities from a defined enum. Core provides a `CapabilityRegistry` for lookup.

## Tradeoffs

| Pro | Con |
|-----|-----|
| Typed, discoverable, self-documenting | Capability enum must be extended for new plugin types |
| Core queries by capability, never by plugin ID | Plugin can register multiple capabilities (adds complexity) |
| Multiple plugins can provide the same capability | Requires conflict resolution for exclusive capabilities |
| Capability = permission boundary for sandboxing | |
| Easy for contributors: "I want to implement X capability" | |

## Consequences

- Capability enum in `core/plugins/api/v1/capabilities.py`
- Each capability has a typed Protocol interface
- `PluginManager.get_provider(capability)` — get first provider
- `PluginManager.get_all_providers(capability)` — get all (e.g., event handlers)
- Capabilities can be exclusive (only one provider, e.g., storage) or additive (multiple, e.g., event handlers)
- Plugin manifest lists capabilities — core validates at load time
- Capability = permission set for sandboxing

## Rejected Options

- **Generic hooks**: Rejected because without typed capabilities, a plugin developer has no way to know "what functions should I implement?" Each hook would need documentation anyway — capabilities make this explicit.
- **Event-only**: Rejected because `StorageService` needs to say "give me a storage provider" not "tell me when someone stores something." Events are for fire-and-forget, capabilities are for request-response.
