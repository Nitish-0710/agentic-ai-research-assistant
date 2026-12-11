from __future__ import annotations

from uuid import UUID

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.models.user import UserModel
from app.repositories.user_repository import UserRepository


class AuthService:
    """Authentication and token lifecycle service per Phase 10.1."""

    def __init__(self, repository: UserRepository) -> None:
        self.repository = repository

    def register_user(self, email: str, password: str) -> UserModel:
        """Register a new user account with hashed password persistence."""
        existing = self.repository.get_by_email(email)
        if existing is not None:
            raise ValueError(f"User with email '{email}' already exists")

        pwd_hash = hash_password(password)
        return self.repository.create(email=email, password_hash=pwd_hash)

    def has_users(self) -> bool:
        return self.repository.session.query(UserModel.id).first() is not None

    def change_password(self, email: str, current: str, new: str) -> bool:
        user = self.authenticate_user(email, current)
        if user is None:
            return False
        user.password_hash = hash_password(new)
        self.repository.session.commit()
        return True

    def authenticate_user(self, email: str, password: str) -> UserModel | None:
        """Authenticate user credentials. Returns UserModel on success, None on failure."""
        user = self.repository.get_by_email(email)
        if user is None or not user.is_active:
            return None

        if not verify_password(password, user.password_hash):
            return None

        return user

    def create_token_for_user(self, user: UserModel) -> str:
        """Generate a signed JWT token containing user identity claims."""
        payload = {
            "sub": str(user.id),
            "email": user.email,
        }
        return create_access_token(payload)

    def get_user_from_token(self, token: str) -> UserModel | None:
        """Validate token and resolve corresponding authenticated user entity."""
        try:
            payload = decode_access_token(token)
            user_id_str = payload.get("sub")
            if not user_id_str:
                return None

            user_id = UUID(user_id_str)
            user = self.repository.get_by_id(user_id)
            if user is None or not user.is_active:
                return None
            return user
        except Exception:
            return None
