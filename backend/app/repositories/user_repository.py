from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import UserModel


class UserRepository:
    """SQLAlchemy repository for user account persistence per Phase 10.1."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def create(self, email: str, password_hash: str) -> UserModel:
        """Create and persist a new user entity."""
        user = UserModel(
            email=email.strip().lower(),
            password_hash=password_hash,
            is_active=True,
        )
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        return user

    def get_by_id(self, user_id: UUID) -> UserModel | None:
        """Retrieve user by primary key UUID."""
        stmt = select(UserModel).where(UserModel.id == user_id)
        return self.session.execute(stmt).scalar_one_or_none()

    def get_by_email(self, email: str) -> UserModel | None:
        """Retrieve user by unique email address."""
        stmt = select(UserModel).where(UserModel.email == email.strip().lower())
        return self.session.execute(stmt).scalar_one_or_none()
