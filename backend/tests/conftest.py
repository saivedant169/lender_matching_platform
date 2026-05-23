"""Shared pytest fixtures.

Tests run against a throwaway SQLite database (set via DATABASE_URL before the app's
settings are read). Each test gets a fresh schema for isolation.
"""
from __future__ import annotations

import os
import tempfile

import pytest

_TMP = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_TMP.close()
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_TMP.name}")

from app.database import SessionLocal, engine  # noqa: E402
from app.models import Base  # noqa: E402
from app.seed import seed_lenders  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh_schema():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def seeded_db(db):
    seed_lenders(db, force=True)
    return db


@pytest.fixture
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:  # lifespan seeds the catalog
        yield test_client
