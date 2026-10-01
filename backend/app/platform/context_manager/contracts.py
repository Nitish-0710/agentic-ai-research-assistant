from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ContextRequest:
    """Encapsulates an agent's request for contextual research knowledge

    per TDD §27.3.
    """

    workspace_id: str
    task_id: str = ""
    query: str = ""
    required_sources: list[str] = field(default_factory=list)
    max_results: int = 20
    # Explicit conversation identifier for conversation memory retrieval.
    # Must be supplied by the caller; never inferred from task_id or workspace_id.
    conversation_id: str = ""


@dataclass
class ContextPackage:
    """Structured context payload delivered to an AI agent prior to task execution

    per TDD §27.5 and §30.3.
    """

    documents: list[Any] = field(default_factory=list)
    memories: list[Any] = field(default_factory=list)
    conversation: list[Any] = field(default_factory=list)
    workflow_results: list[Any] = field(default_factory=list)
    sources: list[Any] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
