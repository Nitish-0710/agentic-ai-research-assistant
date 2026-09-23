from fastapi import Depends
from sqlalchemy.orm import Session

from app.api.dependencies.database import get_db
from app.repositories.workspace_repository import WorkspaceRepository
from app.services.workspace_service import WorkspaceService


def get_workspace_service(
    session: Session = Depends(get_db),
) -> WorkspaceService:
    """Dependency provider constructing WorkspaceService with the request
    database session.
    """
    repository = WorkspaceRepository(session=session)
    return WorkspaceService(repository=repository)
