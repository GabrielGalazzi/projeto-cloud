from datetime import timezone

from boto3.dynamodb.conditions import Key

from app.core.database import PAYMENTS_STATUS_INDEX, PAYMENTS_USER_INDEX
from app.models.payment import Payment, PaymentStatus
from app.schemas.payment import PaymentCreate, PaymentUpdate
from app.models.user import utc_now


class PaymentRepository:
    def __init__(self, payments_table, counters_table) -> None:
        self.payments_table = payments_table
        self.counters_table = counters_table

    def _next_id(self) -> int:
        response = self.counters_table.update_item(
            Key={"name": "payments"},
            UpdateExpression="ADD current_value :inc",
            ExpressionAttributeValues={":inc": 1},
            ReturnValues="UPDATED_NEW",
        )
        return int(response["Attributes"]["current_value"])

    def _scan_all(self) -> list[dict]:
        items: list[dict] = []
        kwargs: dict = {}
        while True:
            response = self.payments_table.scan(**kwargs)
            items.extend(response.get("Items", []))
            last_key = response.get("LastEvaluatedKey")
            if not last_key:
                break
            kwargs["ExclusiveStartKey"] = last_key
        return items

    def create(self, payload: PaymentCreate) -> Payment:
        now = utc_now()
        payment = Payment(
            id=self._next_id(),
            user_id=payload.user_id,
            amount=payload.amount,
            currency=payload.currency,
            status=payload.status,
            description=payload.description,
            created_at=now,
            updated_at=now,
        )
        self.payments_table.put_item(Item=self._to_item(payment))
        return payment

    def list(
        self,
        offset: int = 0,
        limit: int = 100,
        user_id: int | None = None,
        status: PaymentStatus | None = None,
    ) -> list[Payment]:
        items = self._scan_all()
        payments = [Payment.model_validate(item) for item in items]
        if user_id is not None:
            payments = [payment for payment in payments if payment.user_id == user_id]
        if status is not None:
            payments = [payment for payment in payments if payment.status == status]
        payments.sort(key=lambda payment: payment.id or 0)
        return payments[offset : offset + limit]

    def get(self, payment_id: int) -> Payment | None:
        response = self.payments_table.get_item(Key={"id": payment_id})
        item = response.get("Item")
        return Payment.model_validate(item) if item else None

    def update(self, payment: Payment, payload: PaymentUpdate) -> Payment:
        data = payload.model_dump(exclude_unset=True)
        updated = payment.model_copy(update={**data})
        self.payments_table.put_item(Item=self._to_item(updated))
        return updated

    def delete(self, payment: Payment) -> None:
        if payment.id is not None:
            self.payments_table.delete_item(Key={"id": payment.id})

    @staticmethod
    def _to_item(payment: Payment) -> dict:
        return {
            "id": payment.id,
            "user_id": payment.user_id,
            "amount": payment.amount,
            "currency": payment.currency,
            "status": payment.status.value,
            "description": payment.description,
            "created_at": payment.created_at.astimezone(timezone.utc).isoformat(),
            "updated_at": payment.updated_at.astimezone(timezone.utc).isoformat(),
        }
