from fastapi import Depends
from sqlalchemy.orm import Session

from app.api.dependencies.database import get_db
from app.platform.runtime import build_project_context_manager
from app.repositories.workspace_repository import WorkspaceRepository
from app.services.workspace_service import WorkspaceService


def get_workspace_service(
    session: Session = Depends(get_db),
) -> WorkspaceService:
    """Dependency provider constructing WorkspaceService with request DB session and ProjectContextManager."""
    repository = WorkspaceRepository(session=session)
    context_manager = build_project_context_manager(session=session)
    return WorkspaceService(
        repository=repository,
        context_manager=context_manager,
    )
