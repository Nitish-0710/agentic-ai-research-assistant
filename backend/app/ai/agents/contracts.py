from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any

from app.platform.context_manager.contracts import ContextPackage


class AgentStatus(enum.StrEnum):
    """Lifecycle availability status of an agent per TDD §21.6."""

    AVAILABLE = "AVAILABLE"
    DISABLED = "DISABLED"
    INITIALIZING = "INITIALIZING"
    UNAVAILABLE = "UNAVAILABLE"


class ExecutionStatus(enum.StrEnum):
    """Execution status of an individual agent invocation per TDD §26.4."""

    PENDING = "PENDING"
    INITIALIZING = "INITIALIZING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    PARTIAL = "PARTIAL"


@dataclass
class AgentDefinition:
    """Metadata definition describing an agent's capabilities per TDD §21.3."""

    agent_id: str
    name: str
    version: str
    capabilities: list[str] = field(default_factory=list)
    supported_inputs: list[str] = field(default_factory=list)
    supported_outputs: list[str] = field(default_factory=list)
    allowed_tools: list[str] = field(default_factory=list)
    status: AgentStatus = AgentStatus.AVAILABLE


@dataclass
class AgentRequest:
    """Structured request payload dispatched to an agent per TDD §30.3."""

    workflow_id: str
    task_id: str
    execution_id: str
    agent_id: str
    objective: str
    input: dict[str, Any] = field(default_factory=dict)
    context: ContextPackage = field(default_factory=ContextPackage)
    allowed_tools: list[str] = field(default_factory=list)


@dataclass
class AgentResponse:
    """Structured response payload returned by an agent per TDD §30.4."""

    execution_id: str
    agent_id: str
    status: ExecutionStatus
    result: dict[str, Any] = field(default_factory=dict)
    evidence: list[Any] = field(default_factory=list)
    sources: list[Any] = field(default_factory=list)
    confidence: float | None = None
    warnings: list[str] = field(default_factory=list)
    error: str | None = None
