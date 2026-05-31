from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status as http_status

from app.core.database import get_user_repository
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate, UserRead, UserUpdate
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


def get_user_service(repository: Annotated[UserRepository, Depends(get_user_repository)]) -> UserService:
    return UserService(repository)


@router.post(
    "",
    response_model=UserRead,
    status_code=http_status.HTTP_201_CREATED,
    summary="Create a user",
    description="Create a user account that can own future payment transactions.",
    response_description="The newly created user.",
    responses={
        409: {"description": "A user with the same email already exists."},
        422: {"description": "Request validation failed."},
    },
)
def create_user(
    payload: UserCreate,
    service: Annotated[UserService, Depends(get_user_service)],
) -> UserRead:
    return service.create_user(payload)


@router.get(
    "",
    response_model=list[UserRead],
    summary="List users",
    description="Return a paginated list of users ordered by id.",
    response_description="A list of users.",
)
def list_users(
    service: Annotated[UserService, Depends(get_user_service)],
    offset: Annotated[int, Query(ge=0, description="Number of users to skip.")] = 0,
    limit: Annotated[int, Query(ge=1, le=100, description="Maximum users to return.")] = 100,
) -> list[UserRead]:
    return service.list_users(offset=offset, limit=limit)


@router.get(
    "/{user_id}",
    response_model=UserRead,
    summary="Get a user",
    description="Retrieve one user by its unique identifier.",
    response_description="The requested user.",
    responses={404: {"description": "User was not found."}},
)
def get_user(
    user_id: Annotated[int, Path(ge=1, description="Unique user identifier.")],
    service: Annotated[UserService, Depends(get_user_service)],
) -> UserRead:
    return service.get_user(user_id)


@router.patch(
    "/{user_id}",
    response_model=UserRead,
    summary="Update a user",
    description="Partially update a user's name, email, or active status.",
    response_description="The updated user.",
    responses={
        404: {"description": "User was not found."},
        409: {"description": "A user with the same email already exists."},
        422: {"description": "Request validation failed."},
    },
)
def update_user(
    user_id: Annotated[int, Path(ge=1, description="Unique user identifier.")],
    payload: UserUpdate,
    service: Annotated[UserService, Depends(get_user_service)],
) -> UserRead:
    return service.update_user(user_id, payload)


@router.delete(
    "/{user_id}",
    status_code=http_status.HTTP_204_NO_CONTENT,
    summary="Delete a user",
    description="Delete one user by id. Related payments should be removed first if the database blocks deletion.",
    response_description="The user was deleted.",
    responses={404: {"description": "User was not found."}},
)
def delete_user(
    user_id: Annotated[int, Path(ge=1, description="Unique user identifier.")],
    service: Annotated[UserService, Depends(get_user_service)],
) -> Response:
    service.delete_user(user_id)
    return Response(status_code=http_status.HTTP_204_NO_CONTENT)
