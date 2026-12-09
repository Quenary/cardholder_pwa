from datetime import datetime
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    field_validator,
    model_validator,
)

from backend.enums.user_role_enum import EUserRole

from .validators import password_validator, username_validator


class UserCreateSchema(BaseModel):
    """User create schema. Passwords required."""

    username: str
    email: EmailStr
    password: str
    confirm_password: str
    setup_token: str | None = None

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        return username_validator(v)

    @field_validator("password", "confirm_password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        return password_validator(v)

    @model_validator(mode="after")
    def check_passwords_match(self) -> Self:
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class UserUpdateSchema(BaseModel):
    """User update schema. Passwords optional.

    current_password is required by the endpoint when the password, the
    email address or the username changes. The first two are enough to take
    the account over, and the username is what the account logs in with.
    """

    username: str
    email: EmailStr
    current_password: str | None = None
    password: str | None = None
    confirm_password: str | None = None

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        return username_validator(v)

    @field_validator("password", "confirm_password")
    @classmethod
    def validate_password(cls, v: str) -> str | None:
        if not v:
            return None
        return password_validator(v)

    @model_validator(mode="after")
    def check_passwords_match(self) -> Self:
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class UserSchema(BaseModel):
    id: int
    username: str
    email: EmailStr
    created_at: datetime
    updated_at: datetime
    role_code: EUserRole
    # True only once two_factor_enabled_at is set. The secret stays on the row.
    two_factor_enabled: bool

    model_config = ConfigDict(from_attributes=True)
