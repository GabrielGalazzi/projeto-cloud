from typing import Annotated
import boto3

from fastapi import APIRouter, Depends, Path, Query, Response, status as http_status

from app.core.database import get_payment_repository, get_user_repository
from app.models.payment import PaymentStatus
from app.repositories.payment_repository import PaymentRepository
from app.repositories.user_repository import UserRepository
from app.schemas.payment import PaymentCreate, PaymentRead, PaymentUpdate
from app.services.payment_service import PaymentService
from app.core.config import settings


router = APIRouter(prefix="/payments", tags=["Payments"])


def get_payment_service(
    payment_repository: Annotated[PaymentRepository, Depends(get_payment_repository)],
    user_repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> PaymentService:
    sqs_client = boto3.client("sqs", region_name=settings.aws_region)
    queue_url = settings.sqs_queue_url  # see config below
    return PaymentService(payment_repository, user_repository, sqs_client, queue_url)


@router.post(
    "",
    response_model=PaymentRead,
    status_code=http_status.HTTP_201_CREATED,
    summary="Create a payment",
    description="Create a payment transaction for an existing user.",
    response_description="The newly created payment.",
    responses={
        404: {"description": "User was not found."},
        422: {"description": "Request validation failed."},
    },
)
def create_payment(
    payload: PaymentCreate,
    service: Annotated[PaymentService, Depends(get_payment_service)],
) -> PaymentRead:
    return service.create_payment(payload)


@router.get(
    "",
    response_model=list[PaymentRead],
    summary="List payments",
    description="Return a paginated list of payments. Results can be filtered by user or status.",
    response_description="A list of payment transactions.",
    responses={404: {"description": "Filtered user was not found."}},
)
def list_payments(
    service: Annotated[PaymentService, Depends(get_payment_service)],
    offset: Annotated[int, Query(ge=0, description="Number of payments to skip.")] = 0,
    limit: Annotated[int, Query(ge=1, le=100, description="Maximum payments to return.")] = 100,
    user_id: Annotated[int | None, Query(ge=1, description="Filter payments by user id.")] = None,
    status: Annotated[PaymentStatus | None, Query(description="Filter payments by status.")] = None,
) -> list[PaymentRead]:
    return service.list_payments(
        offset=offset,
        limit=limit,
        user_id=user_id,
        payment_status=status,
    )


@router.get(
    "/{payment_id}",
    response_model=PaymentRead,
    summary="Get a payment",
    description="Retrieve one payment transaction by its unique identifier.",
    response_description="The requested payment.",
    responses={404: {"description": "Payment was not found."}},
)
def get_payment(
    payment_id: Annotated[int, Path(ge=1, description="Unique payment identifier.")],
    service: Annotated[PaymentService, Depends(get_payment_service)],
) -> PaymentRead:
    return service.get_payment(payment_id)


@router.patch(
    "/{payment_id}",
    response_model=PaymentRead,
    summary="Update a payment",
    description="Partially update a payment's amount, currency, status, or description.",
    response_description="The updated payment.",
    responses={
        404: {"description": "Payment was not found."},
        422: {"description": "Request validation failed."},
    },
)
def update_payment(
    payment_id: Annotated[int, Path(ge=1, description="Unique payment identifier.")],
    payload: PaymentUpdate,
    service: Annotated[PaymentService, Depends(get_payment_service)],
) -> PaymentRead:
    return service.update_payment(payment_id, payload)


@router.delete(
    "/{payment_id}",
    status_code=http_status.HTTP_204_NO_CONTENT,
    summary="Delete a payment",
    description="Delete one payment transaction by id.",
    response_description="The payment was deleted.",
    responses={404: {"description": "Payment was not found."}},
)
def delete_payment(
    payment_id: Annotated[int, Path(ge=1, description="Unique payment identifier.")],
    service: Annotated[PaymentService, Depends(get_payment_service)],
) -> Response:
    service.delete_payment(payment_id)
    return Response(status_code=http_status.HTTP_204_NO_CONTENT)
