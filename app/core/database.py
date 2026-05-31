from __future__ import annotations

from collections.abc import Generator
from functools import lru_cache

import boto3
from botocore.exceptions import ClientError

from app.core.config import settings

USERS_EMAIL_INDEX = "email-index"
PAYMENTS_USER_INDEX = "user-id-index"
PAYMENTS_STATUS_INDEX = "status-index"
COUNTER_ID = "current_value"


@lru_cache

def get_dynamodb_resource():
    resource_kwargs: dict[str, str] = {"region_name": settings.aws_region}
    if settings.dynamodb_endpoint_url:
        resource_kwargs["endpoint_url"] = settings.dynamodb_endpoint_url
    return boto3.resource("dynamodb", **resource_kwargs)



def get_users_table():
    return get_dynamodb_resource().Table(settings.users_table_name)



def get_payments_table():
    return get_dynamodb_resource().Table(settings.payments_table_name)



def get_counters_table():
    return get_dynamodb_resource().Table(settings.counters_table_name)



def create_db_and_tables() -> None:
    dynamodb = get_dynamodb_resource()
    client = dynamodb.meta.client

    tables_to_create = [
        {
            "TableName": settings.users_table_name,
            "AttributeDefinitions": [
                {"AttributeName": "id", "AttributeType": "N"},
                {"AttributeName": "email", "AttributeType": "S"},
            ],
            "KeySchema": [{"AttributeName": "id", "KeyType": "HASH"}],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": USERS_EMAIL_INDEX,
                    "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                }
            ],
        },
        {
            "TableName": settings.payments_table_name,
            "AttributeDefinitions": [
                {"AttributeName": "id", "AttributeType": "N"},
                {"AttributeName": "user_id", "AttributeType": "N"},
                {"AttributeName": "status", "AttributeType": "S"},
            ],
            "KeySchema": [{"AttributeName": "id", "KeyType": "HASH"}],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": PAYMENTS_USER_INDEX,
                    "KeySchema": [{"AttributeName": "user_id", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": PAYMENTS_STATUS_INDEX,
                    "KeySchema": [{"AttributeName": "status", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
        },
        {
            "TableName": settings.counters_table_name,
            "AttributeDefinitions": [{"AttributeName": "name", "AttributeType": "S"}],
            "KeySchema": [{"AttributeName": "name", "KeyType": "HASH"}],
        },
    ]

    for table_spec in tables_to_create:
        table_name = table_spec["TableName"]
        try:
            dynamodb.create_table(BillingMode="PAY_PER_REQUEST", **table_spec)
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code")
            if error_code != "ResourceInUseException":
                raise
        else:
            dynamodb.Table(table_name).wait_until_exists()



def next_counter_value(counter_name: str) -> int:
    counters_table = get_counters_table()
    response = counters_table.update_item(
        Key={"name": counter_name},
        UpdateExpression="ADD current_value :inc",
        ExpressionAttributeValues={":inc": 1},
        ReturnValues="UPDATED_NEW",
    )
    return int(response["Attributes"][COUNTER_ID])



def get_user_repository():
    from app.repositories.user_repository import UserRepository

    return UserRepository(get_users_table(), get_counters_table())



def get_payment_repository():
    from app.repositories.payment_repository import PaymentRepository

    return PaymentRepository(get_payments_table(), get_counters_table())
