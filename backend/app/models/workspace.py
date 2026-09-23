from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.platform.workspace.domain import Workspace, WorkspaceStatus


class WorkspaceModel(Base):
    """SQLAlchemy persistence model for research workspaces."""

    __tablename__ = "workspaces"

    id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    owner_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=True,
        index=True,
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    root_path: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=WorkspaceStatus.INDEXING.value,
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

    def to_domain(self) -> Workspace:
        """Convert SQLAlchemy model instance to domain Workspace entity."""
        return Workspace(
            id=self.id,
            name=self.name,
            root_path=self.root_path,
            status=self.status,
            created_at=self.created_at,
            updated_at=self.updated_at,
            owner_id=self.owner_id,
        )

    @classmethod
    def from_domain(cls, workspace: Workspace) -> "WorkspaceModel":
        """Create SQLAlchemy model instance from domain Workspace entity."""
        return cls(
            id=workspace.id,
            name=workspace.name,
            root_path=workspace.root_path,
            status=workspace.status,
            created_at=workspace.created_at,
            updated_at=workspace.updated_at,
            owner_id=workspace.owner_id,
        )
