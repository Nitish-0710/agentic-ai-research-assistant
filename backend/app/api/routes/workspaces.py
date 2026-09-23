from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.dependencies.workspace import get_workspace_service
from app.platform.workspace.domain import Workspace
from app.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceListResponse,
    WorkspaceRead,
)
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.post("", response_model=WorkspaceRead, status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: WorkspaceCreate,
    service: WorkspaceService = Depends(get_workspace_service),
) -> Workspace:
    """Register a new research workspace per TDD §57.1."""
    return service.register_workspace(
        name=payload.name,
        root_path=payload.root_path,
        owner_id=payload.owner_id,
    )


@router.get("", response_model=WorkspaceListResponse)
def list_workspaces(
    owner_id: UUID | None = None,
    service: WorkspaceService = Depends(get_workspace_service),
) -> WorkspaceListResponse:
    """List workspaces per TDD §57.2."""
    workspaces = service.list_workspaces(owner_id=owner_id)
    return WorkspaceListResponse(
        items=[WorkspaceRead.model_validate(w) for w in workspaces]
    )


@router.get("/{workspace_id}", response_model=WorkspaceRead)
def get_workspace(
    workspace_id: UUID,
    service: WorkspaceService = Depends(get_workspace_service),
) -> Workspace:
    """Retrieve workspace details by ID per TDD §57.3."""
    return service.get_workspace(workspace_id=workspace_id)


@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workspace(
    workspace_id: UUID,
    service: WorkspaceService = Depends(get_workspace_service),
) -> None:
    """Delete workspace registration per TDD §57.4."""
    service.delete_workspace(workspace_id=workspace_id)
