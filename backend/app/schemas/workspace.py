from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.platform.workspace.domain import WorkspaceStatus


class WorkspaceCreate(BaseModel):
    """Schema for workspace registration/creation."""

    name: str = Field(..., min_length=1, max_length=255)
    root_path: str = Field(..., min_length=1)
    owner_id: UUID | None = None
    status: str = Field(default=WorkspaceStatus.INDEXING.value, max_length=50)


class WorkspaceUpdate(BaseModel):
    """Schema for updating workspace metadata.

    Note: root_path is immutable per the authoritative architecture.
    """

    name: str | None = Field(default=None, min_length=1, max_length=255)
    status: str | None = Field(default=None, min_length=1, max_length=50)


class WorkspaceRead(BaseModel):
    """Schema for reading workspace details."""

    id: UUID
    name: str
    root_path: str
    status: str
    created_at: datetime
    updated_at: datetime
    owner_id: UUID | None = None

    model_config = ConfigDict(from_attributes=True)


class WorkspaceListResponse(BaseModel):
    """Schema for listing workspaces per TDD §57.2."""

    items: list[WorkspaceRead]
