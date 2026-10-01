from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.api.dependencies.database import get_db
from app.models.user import UserModel
from app.platform.workspace.domain import Workspace
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService

security_scheme = HTTPBearer(auto_error=False)


def get_auth_service(session: Session = Depends(get_db)) -> AuthService:
    """Dependency provider constructing AuthService with DB session."""
    repository = UserRepository(session=session)
    return AuthService(repository=repository)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserModel:
    """Standard authentication dependency reading Bearer token and resolving current user per Phase 10.1.

    Raises HTTP 401 for missing, invalid, or expired tokens.
    """
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = auth_service.get_user_from_token(credentials.credentials)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


def verify_workspace_ownership(
    workspace: Workspace,
    current_user: UserModel,
) -> None:
    """Authorization check verifying workspace ownership per Phase 10.1.

    Raises HTTP 403 if the workspace is owned by another user.
    """
    if workspace.owner_id is not None and workspace.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: You do not have permission to access this workspace",
        )
