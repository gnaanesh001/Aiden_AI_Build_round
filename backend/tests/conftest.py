"""Shared test fixtures and configuration."""

from __future__ import annotations

import pytest
from app.db.base import Base
from app.db.session import get_engine
from app.main import app
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def setup_test_db() -> None:
    """Reset the database tables before each test for test isolation."""
    engine = get_engine()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


@pytest.fixture()
def client() -> TestClient:
    """FastAPI test client for integration tests."""
    return TestClient(app)
