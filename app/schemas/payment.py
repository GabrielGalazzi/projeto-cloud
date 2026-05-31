from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, field_validator

from app.models.payment import PaymentStatus


class PaymentBase(BaseModel):
    user_id: int
    amount: Decimal
    currency: str = "BRL"
    status: PaymentStatus = PaymentStatus.pending
    description: str | None = None

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: Decimal) -> Decimal:
        if value <= 0:
            raise ValueError("Amount must be greater than zero.")
        return value

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        value = value.strip().upper()
        if len(value) != 3:
            raise ValueError("Currency must be a 3-letter ISO code.")
        return value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if len(value) > 255:
            raise ValueError("Description must have at most 255 characters.")
        return value or None


class PaymentCreate(PaymentBase):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "user_id": 1,
                    "amount": "149.90",
                    "currency": "BRL",
                    "status": "pending",
                    "description": "Course material payment",
                }
            ]
        }
    )


class PaymentUpdate(BaseModel):
    amount: Decimal | None = None
    currency: str | None = None
    status: PaymentStatus | None = None
    description: str | None = None

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value: Decimal | None) -> Decimal | None:
        if value is not None and value <= 0:
            raise ValueError("Amount must be greater than zero.")
        return value

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip().upper()
        if len(value) != 3:
            raise ValueError("Currency must be a 3-letter ISO code.")
        return value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if len(value) > 255:
            raise ValueError("Description must have at most 255 characters.")
        return value or None

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "status": "approved",
                    "description": "Payment confirmed by provider",
                }
            ]
        }
    )


class PaymentRead(BaseModel):
    id: int
    user_id: int
    amount: Decimal
    currency: str
    status: PaymentStatus
    description: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": 1,
                "user_id": 1,
                "amount": "149.90",
                "currency": "BRL",
                "status": "pending",
                "description": "Course material payment",
                "created_at": "2026-05-03T12:00:00Z",
                "updated_at": "2026-05-03T12:00:00Z",
            }
        }
    )
