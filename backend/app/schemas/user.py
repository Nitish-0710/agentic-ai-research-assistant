from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    """Schema for creating a new user account."""

    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=6)


class UserRead(BaseModel):
    """Schema for user details responses. Never exposes password_hash."""

    id: UUID
    email: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
