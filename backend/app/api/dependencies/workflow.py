from fastapi import Depends
from sqlalchemy.orm import Session

from app.api.dependencies.database import get_db
from app.platform.runtime import build_project_context_manager
from app.repositories.workspace_repository import WorkspaceRepository
from app.services.workflow_service import WorkflowService
from app.services.workspace_service import WorkspaceService


def get_workflow_service(
    session: Session = Depends(get_db),
) -> WorkflowService:
    """Dependency provider constructing WorkflowService with request DB session and ProjectContextManager."""
    ws_repository = WorkspaceRepository(session=session)
    context_manager = build_project_context_manager(session=session)
    ws_service = WorkspaceService(
        repository=ws_repository,
        context_manager=context_manager,
    )
    return WorkflowService(session=session, workspace_service=ws_service)
