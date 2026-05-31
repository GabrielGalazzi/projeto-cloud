from collections.abc import Iterable
from datetime import datetime, timezone

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from app.models.user import User, utc_now
from app.schemas.user import UserCreate, UserUpdate
from app.core.database import USERS_EMAIL_INDEX


class UserRepository:
    def __init__(self, users_table, counters_table) -> None:
        self.users_table = users_table
        self.counters_table = counters_table

    def _next_id(self) -> int:
        response = self.counters_table.update_item(
            Key={"name": "users"},
            UpdateExpression="ADD current_value :inc",
            ExpressionAttributeValues={":inc": 1},
            ReturnValues="UPDATED_NEW",
        )
        return int(response["Attributes"]["current_value"])

    def _scan_all(self) -> list[dict]:
        items: list[dict] = []
        kwargs: dict = {}
        while True:
            response = self.users_table.scan(**kwargs)
            items.extend(response.get("Items", []))
            last_key = response.get("LastEvaluatedKey")
            if not last_key:
                break
            kwargs["ExclusiveStartKey"] = last_key
        return items

    def create(self, payload: UserCreate) -> User:
        now = utc_now()
        user = User(
            id=self._next_id(),
            name=payload.name,
            email=str(payload.email),
            is_active=payload.is_active,
            created_at=now,
            updated_at=now,
        )
        self.users_table.put_item(Item=self._to_item(user))
        return user

    def list(self, offset: int = 0, limit: int = 100) -> list[User]:
        items = self._scan_all()
        users = [User.model_validate(item) for item in items]
        users.sort(key=lambda user: user.id or 0)
        return users[offset : offset + limit]

    def get(self, user_id: int) -> User | None:
        response = self.users_table.get_item(Key={"id": user_id})
        item = response.get("Item")
        return User.model_validate(item) if item else None

    def get_by_email(self, email: str) -> User | None:
        response = self.users_table.query(
            IndexName=USERS_EMAIL_INDEX,
            KeyConditionExpression=Key("email").eq(email),
            Limit=1,
        )
        items = response.get("Items", [])
        return User.model_validate(items[0]) if items else None

    def update(self, user: User, payload: UserUpdate) -> User:
        data = payload.model_dump(exclude_unset=True)
        updated = user.model_copy(update={**data, "updated_at": utc_now()})
        self.users_table.put_item(Item=self._to_item(updated))
        return updated

    def delete(self, user: User) -> None:
        if user.id is not None:
            self.users_table.delete_item(Key={"id": user.id})

    @staticmethod
    def _to_item(user: User) -> dict:
        return {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "is_active": user.is_active,
            "created_at": user.created_at.astimezone(timezone.utc).isoformat(),
            "updated_at": user.updated_at.astimezone(timezone.utc).isoformat(),
        }
