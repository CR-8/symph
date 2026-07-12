# ADR-006: Intelligence Layer — Interfaces Only in Core

**Status:** Accepted

## Context

AI is a core differentiator for Symph, but shipping AI models with the core package would:
1. Add 500MB+ of model dependencies
2. Require GPU support (increases system requirements)
3. Force every user to download models, even if they don't use AI
4. Pin us to specific model versions
5. Create security surface area (model loading, arbitrary code execution)

## Alternatives Considered

1. **Ship AI in core** (original): Embedding generation, semantic search, recommendations all implemented in `core/`. Convenient for users. Heavy for everyone else.
2. **Intelligence Layer interfaces only**: Core defines protocols. Zero implementations. All AI is plugin-provided.
3. **Sidecar AI service**: Separate Docker container for AI. Adds operational complexity. Breaks personal mode.
4. **Lazy-load AI**: Import-only-when-used. Reduces startup cost but not download size.

## Decision

Define an **Intelligence Layer** in `core/plugins/api/v1/` containing **only interfaces**:

- `IEmbeddingProvider`
- `IRecommendationProvider`
- `IClassificationProvider`
- `ILLMProvider`
- `IFeatureExtractionProvider`
- `IAgentProvider`

No implementations. No model downloads. Zero AI dependencies in core.

## Tradeoffs

| Pro | Con |
|-----|-----|
| Core package stays small (~5MB) | Users must install a plugin for AI features |
| No AI dependencies = smaller attack surface | Plugin discoverability requires a registry |
| Users choose their AI provider (local, OpenAI, Anthropic, Ollama) | AI features don't work out of the box |
| Providers compete on quality and price | |
| Future-proof: new AI capabilities don't require core upgrades | |

## Consequences

- Core's `pyproject.toml` has zero AI dependencies (`sentence-transformers`, `torch`, `onnxruntime` are extension-only)
- The `mediascanner` emits events; AI plugins subscribe to those events to generate embeddings
- The `/api/v1/search/semantic` endpoint is gated behind feature flag `search_semantic` and returns 404 if no provider registered
- First-party extension `ai-embeddings-local` ships `sentence-transformers` via ONNX for local inference
- Third-party plugins can provide OpenAI, Anthropic, Ollama, or custom model support
- Feature flag `ai` gates all Intelligence Layer features

## Rejected Options

- **Ship AI in core**: Rejected because it forces AI on every user. A user with a Raspberry Pi Zero doesn't need sentence-transformers loaded into memory.
- **Sidecar AI service**: Rejected because it breaks the single-process personal mode. Symph should work with `pip install symph && symph start`.
