"""FastAPI dependency injection providers for database and repositories."""

from __future__ import annotations

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.ingestion.service import IngestionService


def get_ingestion_service(session: Session = Depends(get_db)) -> IngestionService:
    """Provide IngestionService dependency."""
    return IngestionService(session)
