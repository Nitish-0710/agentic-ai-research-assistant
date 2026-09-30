from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class AgentRunModel(Base):
    """SQLAlchemy persistence model for agent execution records per TDD §55.2.

    Each AgentRunModel records one agent execution: who ran, what input was
    provided, what the result was, and what status/error was returned.
    Provides the execution-history traceability chain:
      Workflow → Task → AgentRun → Evaluation (per TDD §55.8).
    """

    __tablename__ = "agent_runs"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    workflow_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("workflows.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    task_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("tasks.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    # Logical agent identifier (e.g. "literature_search_agent")
    agent_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )
    # Agent semantic version string at time of execution (per TDD §55.4)
    agent_version: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )
    # Execution identifier supplied by the dispatcher
    execution_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="PENDING",
        index=True,
    )
    # JSON-serialised input dict (per TDD §55.5 — large context may be referenced, not copied)
    input_data: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    # JSON-serialised result dict (per TDD §55.6)
    output_data: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    # Structured error description when status == FAILED (per TDD §55.7)
    error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    workflow: Mapped["WorkflowModel"] = relationship(
        "WorkflowModel",
        back_populates="agent_runs",
    )
    task: Mapped["TaskModel | None"] = relationship(
        "TaskModel",
        back_populates="agent_runs",
    )
