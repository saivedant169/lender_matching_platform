"""FastAPI application entrypoint.

On startup it creates tables (idempotent) and seeds the lender catalog if empty, so a
fresh checkout is fully functional after ``uvicorn app.main:app`` with no extra steps.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import api_router
from .config import get_settings
from .database import SessionLocal, engine
from .models import Base
from .seed import seed_lenders

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    if settings.seed_on_startup:
        with SessionLocal() as db:
            seed_lenders(db)
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Loan underwriting and lender matching for equipment finance.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health", tags=["Meta"])
def health():
    return {"status": "ok"}


@app.get("/", tags=["Meta"])
def root():
    return {"name": settings.app_name, "docs": "/docs", "health": "/health"}
