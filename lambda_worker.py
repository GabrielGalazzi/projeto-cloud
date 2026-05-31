import json
import logging

from app.core.database import get_payment_repository
from app.models.payment import PaymentStatus
from app.models.user import utc_now
from app.schemas.payment import PaymentUpdate

logger = logging.getLogger()
logger.setLevel(logging.INFO)

payment_repository = get_payment_repository()


def handler(event, context):
    records = event.get("Records", [])
    processed = 0

    for record in records:
        body = json.loads(record["body"])
        payment_id = int(body["payment_id"])

        payment = payment_repository.get(payment_id)
        if payment is None:
            logger.warning("Payment %s not found", payment_id)
            continue

        payment.updated_at = utc_now()

        # Temporary worker logic: approve the payment.
        # You can replace this later with real business logic.
        payment_repository.update(
            payment,
            PaymentUpdate(status=PaymentStatus.approved),
        )

        logger.info("Payment %s approved", payment_id)
        processed += 1

    return {"processed": processed}