from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Payments API"
    app_version: str = "1.0.0"
    app_description: str = "REST API for managing users and payments."
    environment: str = "development"

    aws_region: str = "us-east-1"
    dynamodb_endpoint_url: str | None = Field(default=None, alias="DYNAMODB_ENDPOINT_URL")
    users_table_name: str = Field(default="payments_users", alias="DYNAMODB_USERS_TABLE")
    payments_table_name: str = Field(default="payments_payments", alias="DYNAMODB_PAYMENTS_TABLE")
    counters_table_name: str = Field(default="payments_counters", alias="DYNAMODB_COUNTERS_TABLE")
    sqs_queue_url: str = Field(default="", alias="SQS_QUEUE_URL")

    create_tables_on_startup: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
