from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class LLMMessage:
    """Represents a single message in an LLM conversation."""

    role: str
    content: str


@dataclass
class LLMRequest:
    """Structured input request payload for LLM generation."""

    prompt: str = ""
    system_prompt: str = ""
    messages: list[LLMMessage] = field(default_factory=list)
    temperature: float | None = None
    max_tokens: int | None = None
    stop_sequences: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class LLMResponse:
    """Structured response payload returned by LLM generation."""

    content: str
    raw_output: Any = None
    model_name: str = ""
    provider: str = ""
    usage: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
