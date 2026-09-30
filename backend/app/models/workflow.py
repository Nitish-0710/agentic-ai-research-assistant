from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class WorkflowModel(Base):
    """SQLAlchemy persistence model for agentic workflow records per TDD §54.2.

    Represents the lifecycle of a single goal-driven adaptive workflow execution.
    Scoped to a Workspace. Statuses mirror WorkflowStatus from workflows/state.py.
    """

    __tablename__ = "workflows"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    workspace_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    goal: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="PENDING",
        index=True,
    )
    # Reference to the currently active plan (nullable — set once planning begins)
    current_plan_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=True,
    )
    iteration: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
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

    # Relationships (using string forward references to avoid circular imports)
    plans: Mapped[list["PlanModel"]] = relationship(
        "PlanModel",
        back_populates="workflow",
        cascade="all, delete-orphan",
        lazy="select",
        foreign_keys="[PlanModel.workflow_id]",
    )
    tasks: Mapped[list["TaskModel"]] = relationship(
        "TaskModel",
        back_populates="workflow",
        cascade="all, delete-orphan",
        lazy="select",
    )
    agent_runs: Mapped[list["AgentRunModel"]] = relationship(
        "AgentRunModel",
        back_populates="workflow",
        cascade="all, delete-orphan",
        lazy="select",
    )
    evaluations: Mapped[list["EvaluationModel"]] = relationship(
        "EvaluationModel",
        back_populates="workflow",
        cascade="all, delete-orphan",
        lazy="select",
    )
    checkpoints: Mapped[list["CheckpointModel"]] = relationship(
        "CheckpointModel",
        back_populates="workflow",
        cascade="all, delete-orphan",
        lazy="select",
    )
