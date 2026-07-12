from __future__ import annotations

import enum


class Capability(str, enum.Enum):
    STORAGE = "storage"
    AUTHENTICATION = "auth"
    METADATA = "metadata"
    STREAMING = "streaming"
    SEARCH = "search"
    AI_EMBEDDING = "ai.embedding"
    AI_RECOMMENDATION = "ai.recommendation"
    AI_CLASSIFICATION = "ai.classification"
    AI_LLM = "ai.llm"
    AI_FEATURE_EXTRACTION = "ai.feature_extraction"
    AI_AGENT = "ai.agent"
    IMPORT = "import"
    EXPORT = "export"
    SYNC = "sync"
    VISUALIZATION = "visualization"
    THEME = "theme"
    NOTIFICATION = "notification"
    ANALYTICS = "analytics"
    CLI_COMMAND = "cli.command"
    WEBHOOK = "webhook"
    EVENT_HANDLER = "event.handler"
