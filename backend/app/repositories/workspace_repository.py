from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.workspace import WorkspaceModel
from app.platform.workspace.domain import Workspace
from app.repositories.workflow_repository import to_uuid
from app.schemas.workspace import WorkspaceCreate


def _as_uuid(value: UUID | str) -> UUID | None:
    try:
        return to_uuid(value)
    except ValueError:
        return None


class WorkspaceRepository:
    """Repository boundary for workspace persistence operations."""

    def __init__(self, session: Session, auto_commit: bool = True) -> None:
        self.session = session
        self.auto_commit = auto_commit

    def create(
        self,
        workspace_data: WorkspaceCreate | Workspace,
        owner_id: UUID | None = None,
    ) -> Workspace:
        """Persist a new workspace record and return its domain representation."""
        if isinstance(workspace_data, Workspace):
            model = WorkspaceModel.from_domain(workspace_data)
        else:
            model = WorkspaceModel(
                name=workspace_data.name,
                root_path=workspace_data.root_path,
                owner_id=owner_id,
                status=workspace_data.status,
            )

        self.session.add(model)
        if self.auto_commit:
            self.session.commit()
            self.session.refresh(model)
        else:
            self.session.flush()
            self.session.refresh(model)

        return model.to_domain()

    def get_by_id(self, workspace_id: UUID) -> Workspace | None:
        """Retrieve a workspace by its unique identifier."""
        stmt = select(WorkspaceModel).where(WorkspaceModel.id == _as_uuid(workspace_id))
        model = self.session.execute(stmt).scalar_one_or_none()
        return model.to_domain() if model is not None else None

    def get_by_root_path(self, root_path: str) -> Workspace | None:
        """Retrieve a workspace matching the given root path, if one exists."""
        stmt = select(WorkspaceModel).where(WorkspaceModel.root_path == root_path)
        model = self.session.execute(stmt).scalars().first()
        return model.to_domain() if model is not None else None

    def list_by_root_path(self, root_path: str) -> list[Workspace]:
        """List all workspaces registered for the given root path."""
        stmt = select(WorkspaceModel).where(WorkspaceModel.root_path == root_path)
        models = self.session.execute(stmt).scalars().all()
        return [m.to_domain() for m in models]

    def list_for_user(self, owner_id: UUID) -> list[Workspace]:
        """List all workspaces owned by a given user."""
        stmt = (
            select(WorkspaceModel)
            .where(WorkspaceModel.owner_id == owner_id)
            .order_by(WorkspaceModel.created_at.desc())
        )
        models = self.session.execute(stmt).scalars().all()
        return [m.to_domain() for m in models]

    def list_all(self) -> list[Workspace]:
        """List all workspaces."""
        stmt = select(WorkspaceModel).order_by(WorkspaceModel.created_at.desc())
        models = self.session.execute(stmt).scalars().all()
        return [m.to_domain() for m in models]

    def update(
        self,
        workspace_id: UUID,
        name: str | None = None,
        status: str | None = None,
    ) -> Workspace | None:
        """Update workspace metadata (name, status).

        Note: root_path is immutable per the authoritative architecture.
        """
        stmt = select(WorkspaceModel).where(WorkspaceModel.id == _as_uuid(workspace_id))
        model = self.session.execute(stmt).scalar_one_or_none()
        if model is None:
            return None

        if name is not None:
            model.name = name
        if status is not None:
            model.status = status

        if self.auto_commit:
            self.session.commit()
            self.session.refresh(model)
        else:
            self.session.flush()
            self.session.refresh(model)

        return model.to_domain()

    def delete(self, workspace_id: UUID) -> bool:
        """Delete a workspace registration by its identifier."""
        stmt = select(WorkspaceModel).where(WorkspaceModel.id == _as_uuid(workspace_id))
        model = self.session.execute(stmt).scalar_one_or_none()
        if model is None:
            return False

        self.session.delete(model)
        if self.auto_commit:
            self.session.commit()
        else:
            self.session.flush()

        return True
