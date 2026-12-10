from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies.auth import get_current_user, verify_workspace_ownership
from app.api.dependencies.workspace import get_workspace_service
from app.models.user import UserModel
from app.platform.workspace.domain import Workspace
from app.platform.workspace.validation import PathTraversalError
from app.schemas.workspace import (
    FileContentRead,
    FileCreateRequest,
    FileDeleteResponse,
    FileRenameRequest,
    FileTreeItem,
    FileWriteRequest,
    WorkspaceCreate,
    WorkspaceListResponse,
    WorkspaceRead,
)
from app.services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.post("", response_model=WorkspaceRead, status_code=status.HTTP_201_CREATED)
def create_workspace(
    payload: WorkspaceCreate,
    current_user: UserModel = Depends(get_current_user),
    service: WorkspaceService = Depends(get_workspace_service),
) -> Workspace:
    """Register a new research workspace with owner derived from authenticated user per TDD §57.1."""
    return service.register_workspace(
        name=payload.name,
        root_path=payload.root_path,
        owner_id=current_user.id,
    )


@router.get("", response_model=WorkspaceListResponse)
def list_workspaces(
    current_user: UserModel = Depends(get_current_user),
    service: WorkspaceService = Depends(get_workspace_service),
) -> WorkspaceListResponse:
    """List workspaces belonging to the authenticated user per TDD §57.2."""
    workspaces = service.list_workspaces(owner_id=current_user.id)
    return WorkspaceListResponse(
        items=[WorkspaceRead.model_validate(w) for w in workspaces]
    )


@router.get("/{workspace_id}", response_model=WorkspaceRead)
def get_workspace(
    workspace_id: UUID,
    current_user: UserModel = Depends(get_current_user),
    service: WorkspaceService = Depends(get_workspace_service),
) -> Workspace:
    """Retrieve workspace details by ID with ownership authorization per TDD §57.3."""
    workspace = service.get_workspace(workspace_id=workspace_id)
    verify_workspace_ownership(workspace, current_user)
    return workspace


@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workspace(
    workspace_id: UUID,
    current_user: UserModel = Depends(get_current_user),
    service: WorkspaceService = Depends(get_workspace_service),
) -> None:
    """Delete workspace registration with ownership authorization per TDD §57.4."""
    workspace = service.get_workspace(workspace_id=workspace_id)
    verify_workspace_ownership(workspace, current_user)
    service.delete_workspace(workspace_id=workspace_id)


# ============================================================================ #
# Workspace Filesystem REST Endpoints (Phase 12.1A)                            #
# ============================================================================ #


@router.get("/{workspace_id}/files/tree", response_model=list[FileTreeItem])
def get_workspace_file_tree(
    workspace_id: UUID,
    path: str = Query(default="", description="Relative subpath within workspace root"),
    recursive: bool = Query(default=True, description="Whether to recursively scan folders"),
    current_user: UserModel = Depends(get_current_user),
    service: WorkspaceService = Depends(get_workspace_service),
) -> list[FileTreeItem]:
    """Retrieve actual file/folder tree of the authorized workspace."""
    workspace = service.get_workspace(workspace_id=workspace_id)
    verify_workspace_ownership(workspace, current_user)

    try:
        tree = service.get_file_tree(workspace_id=workspace_id, subpath=path, recursive=recursive)
        return [FileTreeItem.model_validate(item) for item in tree]
    except PathTraversalError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
    except (FileNotFoundError, NotADirectoryError) as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.get("/{workspace_id}/files/content", response_model=FileContentRead)
def read_workspace_file_content(
    workspace_id: UUID,
    path: str = Query(..., description="Relative file path within workspace root"),
    current_user: UserModel = Depends(get_current_user),
    service: WorkspaceService = Depends(get_workspace_service),
) -> FileContentRead:
    """Read actual text content of a file within the authorized workspace."""
    workspace = service.get_workspace(workspace_id=workspace_id)
    verify_workspace_ownership(workspace, current_user)

    try:
        res = service.read_file(workspace_id=workspace_id, path=path)
        return FileContentRead.model_validate(res)
    except PathTraversalError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
    except FileNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    except IsADirectoryError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.put("/{workspace_id}/files/content", response_model=FileContentRead)
def write_workspace_file_content(
    workspace_id: UUID,
    payload: FileWriteRequest,
    current_user: UserModel = Depends(get_current_user),
    service: WorkspaceService = Depends(get_workspace_service),
) -> FileContentRead:
    """Write or update text content of a file within the authorized workspace."""
    workspace = service.get_workspace(workspace_id=workspace_id)
    verify_workspace_ownership(workspace, current_user)

    try:
        res = service.write_file(
            workspace_id=workspace_id,
            path=payload.relative_path,
            content=payload.content,
        )
        return FileContentRead.model_validate(res)
    except PathTraversalError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
    except IsADirectoryError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post(
    "/{workspace_id}/files/create",
    response_model=FileTreeItem,
    status_code=status.HTTP_201_CREATED,
)
def create_workspace_file_or_dir(
    workspace_id: UUID,
    payload: FileCreateRequest,
    current_user: UserModel = Depends(get_current_user),
    service: WorkspaceService = Depends(get_workspace_service),
) -> FileTreeItem:
    """Create a new file or directory inside the authorized workspace."""
    workspace = service.get_workspace(workspace_id=workspace_id)
    verify_workspace_ownership(workspace, current_user)

    try:
        res = service.create_file_or_dir(
            workspace_id=workspace_id,
            path=payload.relative_path,
            is_dir=payload.is_dir,
            content=payload.content,
        )
        return FileTreeItem.model_validate(res)
    except PathTraversalError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
    except FileExistsError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.post("/{workspace_id}/files/rename", response_model=FileTreeItem)
def rename_workspace_file_or_dir(
    workspace_id: UUID,
    payload: FileRenameRequest,
    current_user: UserModel = Depends(get_current_user),
    service: WorkspaceService = Depends(get_workspace_service),
) -> FileTreeItem:
    """Rename or move a file or folder inside the authorized workspace."""
    workspace = service.get_workspace(workspace_id=workspace_id)
    verify_workspace_ownership(workspace, current_user)

    try:
        res = service.rename_file_or_dir(
            workspace_id=workspace_id,
            old_path=payload.old_path,
            new_path=payload.new_path,
        )
        return FileTreeItem.model_validate(res)
    except PathTraversalError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
    except FileNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    except FileExistsError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.delete("/{workspace_id}/files", response_model=FileDeleteResponse)
def delete_workspace_file_or_dir(
    workspace_id: UUID,
    path: str = Query(..., description="Relative path of file or directory to delete"),
    current_user: UserModel = Depends(get_current_user),
    service: WorkspaceService = Depends(get_workspace_service),
) -> FileDeleteResponse:
    """Delete a file or directory within the authorized workspace."""
    workspace = service.get_workspace(workspace_id=workspace_id)
    verify_workspace_ownership(workspace, current_user)

    try:
        service.delete_file_or_dir(workspace_id=workspace_id, path=path)
        return FileDeleteResponse(
            success=True,
            message=f"Successfully deleted '{path}'",
            deleted_path=path,
        )
    except PathTraversalError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e)) from e
    except FileNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e

