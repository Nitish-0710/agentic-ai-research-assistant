from __future__ import annotations

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class CheckpointModel(Base):
    """SQLAlchemy persistence model for workflow checkpoints per TDD §54.8.

    Provides recoverable workflow boundaries. Each checkpoint captures a
    JSON-serialised snapshot of the WorkflowState at a given iteration,
    mirroring the in-memory WorkflowCheckpoint dataclass defined in
    app.ai.workflows.checkpoints.
    """

    __tablename__ = "checkpoints"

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
    # JSON-serialised WorkflowState snapshot (per TDD §54.8)
    state_snapshot: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    # Status value of the workflow at checkpoint time
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="RUNNING",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    workflow: Mapped["WorkflowModel"] = relationship(
        "WorkflowModel",
        back_populates="checkpoints",
    )
