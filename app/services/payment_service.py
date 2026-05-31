import json
from fastapi import HTTPException, status

from app.models.payment import Payment, PaymentStatus
from app.models.user import utc_now
from app.repositories.payment_repository import PaymentRepository
from app.repositories.user_repository import UserRepository
from app.schemas.payment import PaymentCreate, PaymentUpdate


class PaymentService:
    def __init__(
        self,
        payment_repository: PaymentRepository,
        user_repository: UserRepository,
        sqs_client,
        queue_url: str,
    ) -> None:
        self.payment_repository = payment_repository
        self.user_repository = user_repository
        self.sqs_client = sqs_client
        self.queue_url = queue_url

    def create_payment(self, payload: PaymentCreate) -> Payment:
        if self.user_repository.get(payload.user_id) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with id {payload.user_id} was not found.",
            )

        payment = self.payment_repository.create(payload)

        self.sqs_client.send_message(
            QueueUrl=self.queue_url,
            MessageBody=json.dumps({"payment_id": payment.id}),
        )

        return payment

    def list_payments(
        self,
        offset: int = 0,
        limit: int = 100,
        user_id: int | None = None,
        payment_status: PaymentStatus | None = None,
    ) -> list[Payment]:
        if user_id is not None and self.user_repository.get(user_id) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with id {user_id} was not found.",
            )
        return self.payment_repository.list(
            offset=offset,
            limit=limit,
            user_id=user_id,
            status=payment_status,
        )

    def get_payment(self, payment_id: int) -> Payment:
        payment = self.payment_repository.get(payment_id)
        if payment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Payment with id {payment_id} was not found.",
            )
        return payment

    def update_payment(self, payment_id: int, payload: PaymentUpdate) -> Payment:
        payment = self.get_payment(payment_id)
        payment.updated_at = utc_now()
        return self.payment_repository.update(payment, payload)

    def delete_payment(self, payment_id: int) -> None:
        payment = self.get_payment(payment_id)
        self.payment_repository.delete(payment)
