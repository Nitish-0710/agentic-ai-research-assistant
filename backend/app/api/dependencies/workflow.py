from fastapi import Depends
from sqlalchemy.orm import Session

from app.api.dependencies.database import get_db
from app.repositories.workspace_repository import WorkspaceRepository
from app.services.workspace_service import WorkspaceService
from app.services.workflow_service import WorkflowService


def get_workflow_service(
    session: Session = Depends(get_db),
) -> WorkflowService:
    """Dependency provider constructing WorkflowService with the request DB session."""
    ws_repository = WorkspaceRepository(session=session)
    ws_service = WorkspaceService(repository=ws_repository)
    return WorkflowService(session=session, workspace_service=ws_service)
