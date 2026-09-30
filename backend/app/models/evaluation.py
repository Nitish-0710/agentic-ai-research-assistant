from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class EvaluationModel(Base):
    """SQLAlchemy persistence model for workflow evaluation records per TDD §54.7.

    Records each Evaluator assessment of workflow progress across iterations.
    Separate from AgentRunModel: AgentRun captures *what the agent did*;
    Evaluation captures *what that means for the research goal* (per TDD §55.8).
    """

    __tablename__ = "evaluations"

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
    iteration: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    goal_completed: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )
    progress_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
    )
    # JSON-serialised list of unmet success criteria strings
    unmet_criteria: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    # Free-text recommendations produced by the Evaluator
    recommendations: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    # Evaluator verdict: e.g. "continue", "replan", "complete"
    verdict: Mapped[str | None] = mapped_column(
        String(50),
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
        back_populates="evaluations",
    )
