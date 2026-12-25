from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    ConfigDict,
    StringConstraints,
    model_validator
)


Role = Literal["admin", "employee"]


class RegisterRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    name: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=2,
            max_length=100
        )
    ]

    email: EmailStr = Field(max_length=255)

    password: str = Field(
        min_length=15,
        max_length=128
    )


class LoginRequest(BaseModel):

    email: EmailStr = Field(max_length=255)

    password: str = Field(
        min_length=1,
        max_length=128
    )


class UserResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: EmailStr
    role: Role
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshRequest(BaseModel):

    refresh_token: str = Field(
        min_length=32,
        max_length=256
    )


class ChangePasswordRequest(BaseModel):

    current_password: str = Field(
        min_length=1,
        max_length=128
    )

    new_password: str = Field(
        min_length=15,
        max_length=128
    )


class UserUpdateRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    role: Role | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_update(self):

        if self.role is None and self.is_active is None:
            raise ValueError(
                "Provide at least one field to update"
            )

        return self