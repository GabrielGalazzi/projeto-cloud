from collections.abc import AsyncIterator
from contextlib import asynccontextmanager


from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import os

from app.api.routes import payments, users
from app.core.config import settings
from app.core.database import create_db_and_tables


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    if settings.create_tables_on_startup:
        create_db_and_tables()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "A clean REST API for university payment-processing assignments. "
        "It manages users and payment transactions with a layered architecture, "
        "DynamoDB persistence, validation, and documented endpoints."
    ),
    contact={
        "name": "Payments API Team",
        "email": "support@example.com",
    },
    openapi_tags=[
        {"name": "Health", "description": "Service health and availability checks."},
        {"name": "Users", "description": "Create, read, update, and delete API users."},
        {"name": "Payments", "description": "Create, read, update, and delete payment transactions."},
    ],
    lifespan=lifespan,
    root_path=os.getenv("ROOT_PATH", ""),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://du40x885xl2p0.cloudfront.net",
        "http://localhost:5173",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(users.router)
app.include_router(payments.router)


@app.get(
    "/health",
    tags=["Health"],
    summary="Check API health",
    response_description="The API is available.",
)
def health_check() -> dict[str, str]:
    return {"status": "ok"}


