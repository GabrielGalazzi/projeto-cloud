from datetime import datetime
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict

from app.models.user import utc_now


class PaymentStatus(str, Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    refunded = "refunded"


class Payment(BaseModel):
    id: int | None = None
    user_id: int
    amount: Decimal
    currency: str = "BRL"
    status: PaymentStatus = PaymentStatus.pending
    description: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
