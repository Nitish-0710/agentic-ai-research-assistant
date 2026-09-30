from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class TaskModel(Base):
    """SQLAlchemy persistence model for executable workflow tasks per TDD §54.5.

    Tasks represent *what needs to be done*; agent selection remains dynamic
    at runtime. A task belongs to a Plan and is workflow-scoped.
    """

    __tablename__ = "tasks"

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
    plan_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("plans.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    # Human-readable unique identifier supplied by the planner (e.g. "task_lit_1")
    task_ref: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )
    objective: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="PENDING",
        index=True,
    )
    priority: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    # JSON-serialised list of required capability strings
    required_capabilities: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    # JSON-serialised list of task_ref dependency identifiers (per TDD §54.6)
    dependencies: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    # Agent assigned at dispatch time (nullable until routing occurs)
    assigned_agent_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    workflow: Mapped["WorkflowModel"] = relationship(
        "WorkflowModel",
        back_populates="tasks",
    )
    plan: Mapped["PlanModel | None"] = relationship(
        "PlanModel",
        back_populates="tasks",
    )
    agent_runs: Mapped[list["AgentRunModel"]] = relationship(
        "AgentRunModel",
        back_populates="task",
        cascade="all, delete-orphan",
        lazy="select",
    )
