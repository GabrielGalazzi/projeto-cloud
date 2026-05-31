from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator


class UserBase(BaseModel):
    name: str
    email: EmailStr
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be empty.")
        if len(value) > 120:
            raise ValueError("Name must have at most 120 characters.")
        return value


class UserCreate(UserBase):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"name": "Ana Souza", "email": "ana.souza@example.com", "is_active": True}
            ]
        }
    )


class UserUpdate(BaseModel):
    name: str | None = None
    email: EmailStr | None = None
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be empty.")
        if len(value) > 120:
            raise ValueError("Name must have at most 120 characters.")
        return value

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"name": "Ana Maria Souza", "is_active": True}
            ]
        }
    )


class UserRead(BaseModel):
    id: int
    name: str
    email: EmailStr
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": 1,
                "name": "Ana Souza",
                "email": "ana.souza@example.com",
                "is_active": True,
                "created_at": "2026-05-03T12:00:00Z",
                "updated_at": "2026-05-03T12:00:00Z",
            }
        }
    )
