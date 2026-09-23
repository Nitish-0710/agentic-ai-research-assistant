from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from uuid import UUID


class WorkspaceStatus(StrEnum):
    INDEXING = "INDEXING"
    READY = "READY"
    INITIALIZING = "INITIALIZING"
    ERROR = "ERROR"


@dataclass
class Workspace:
    """Domain representation of a research workspace."""

    id: UUID
    name: str
    root_path: str
    status: str
    created_at: datetime
    updated_at: datetime
    owner_id: UUID | None = None
