"""Database module init and table creation helper."""

from __future__ import annotations

from app.db.base import Base
from app.db.models import Dataset, EngagementRecord, IngestionError
from app.db.session import get_engine

__all__ = ["Base", "Dataset", "EngagementRecord", "IngestionError", "init_db"]


def init_db() -> None:
    """Create all database tables if they do not exist."""
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
