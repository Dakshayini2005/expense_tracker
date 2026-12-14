"""User schemas."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=3,
        max_length=50,
        pattern=r"^[A-Za-z0-9_.-]+$",
    ),
]


class UserCreate(BaseModel):
    """Payload for registering a new user."""

    username: Username
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("username", "email")
    @classmethod
    def _lowercase(cls, value: str) -> str:
        """Usernames and emails are case-insensitive, so store them in lowercase."""
        return value.lower()

    @field_validator("password")
    @classmethod
    def _password_strength(cls, value: str) -> str:
        """Require at least one letter and one digit."""
        if not any(char.isalpha() for char in value) or not any(char.isdigit() for char in value):
            raise ValueError("Password must contain at least one letter and one digit")
        return value


class UserRead(BaseModel):
    """User data returned by the API (never includes the password hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    created_at: datetime
