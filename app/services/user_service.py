from fastapi import HTTPException, status

from app.models.user import User, utc_now
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate, UserUpdate


class UserService:
    def __init__(self, repository: UserRepository) -> None:
        self.repository = repository

    def create_user(self, payload: UserCreate) -> User:
        existing_user = self.repository.get_by_email(str(payload.email))
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"User with email '{payload.email}' already exists.",
            )
        return self.repository.create(payload)

    def list_users(self, offset: int = 0, limit: int = 100) -> list[User]:
        return self.repository.list(offset=offset, limit=limit)

    def get_user(self, user_id: int) -> User:
        user = self.repository.get(user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User with id {user_id} was not found.",
            )
        return user

    def update_user(self, user_id: int, payload: UserUpdate) -> User:
        user = self.get_user(user_id)
        if payload.email is not None:
            existing_user = self.repository.get_by_email(str(payload.email))
            if existing_user and existing_user.id != user_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"User with email '{payload.email}' already exists.",
                )
        user.updated_at = utc_now()
        return self.repository.update(user, payload)

    def delete_user(self, user_id: int) -> None:
        user = self.get_user(user_id)
        self.repository.delete(user)
