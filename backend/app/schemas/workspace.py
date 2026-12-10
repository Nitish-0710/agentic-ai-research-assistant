from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.platform.workspace.domain import WorkspaceStatus


class WorkspaceCreate(BaseModel):
    """Schema for workspace registration/creation."""

    name: str = Field(..., min_length=1, max_length=255)
    root_path: str = Field(..., min_length=1)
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


class FileTreeItem(BaseModel):
    """Schema representing a file or directory node in workspace explorer tree."""

    name: str
    relative_path: str
    is_dir: bool
    is_file: bool
    size: int = 0
    modified_at: float = 0.0
    extension: str = ""
    children: list["FileTreeItem"] | None = None


class FileContentRead(BaseModel):
    """Schema representing file content retrieved from workspace."""

    relative_path: str
    content: str
    size: int = 0
    modified_at: float = 0.0


class FileWriteRequest(BaseModel):
    """Schema for writing or updating a file in workspace."""

    relative_path: str = Field(..., min_length=1)
    content: str


class FileCreateRequest(BaseModel):
    """Schema for creating a new file or directory in workspace."""

    relative_path: str = Field(..., min_length=1)
    is_dir: bool = False
    content: str = ""


class FileRenameRequest(BaseModel):
    """Schema for renaming or moving a file or directory in workspace."""

    old_path: str = Field(..., min_length=1)
    new_path: str = Field(..., min_length=1)


class FileDeleteResponse(BaseModel):
    """Schema for response after deleting a file or directory in workspace."""

    success: bool
    message: str
    deleted_path: str

