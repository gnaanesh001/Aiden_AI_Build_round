"""Data access repository for datasets, engagement records, and ingestion errors."""

from __future__ import annotations

from typing import Any

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.db.models import Dataset, EngagementRecord, IngestionError


class DatasetRepository:
    """Encapsulates all database operations for datasets and records."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def get_by_id(self, dataset_id: str) -> Dataset | None:
        """Fetch a dataset by UUID string."""
        return self.session.execute(
            select(Dataset).where(Dataset.id == dataset_id)
        ).scalar_one_or_none()

    def get_by_sha256(self, content_sha256: str) -> Dataset | None:
        """Fetch a dataset by its content hash to support idempotent uploads."""
        return self.session.execute(
            select(Dataset).where(Dataset.content_sha256 == content_sha256)
        ).scalar_one_or_none()

    def list_all(self) -> list[Dataset]:
        """List all datasets ordered by upload time descending."""
        return list(
            self.session.execute(select(Dataset).order_by(Dataset.uploaded_at.desc()))
            .scalars()
            .all()
        )

    def create(self, dataset: Dataset) -> Dataset:
        """Add and flush a new dataset."""
        self.session.add(dataset)
        self.session.flush()
        return dataset

    def delete(self, dataset: Dataset) -> None:
        """Delete dataset; cascading removes records and errors."""
        self.session.delete(dataset)
        self.session.flush()

    def bulk_insert_records(self, records: list[dict[str, Any]], chunk_size: int = 2000) -> None:
        """Bulk insert engagement records using SQLAlchemy Core."""
        if not records:
            return
        for i in range(0, len(records), chunk_size):
            chunk = records[i : i + chunk_size]
            self.session.execute(insert(EngagementRecord), chunk)
        self.session.flush()

    def bulk_insert_errors(self, errors: list[dict[str, Any]], chunk_size: int = 2000) -> None:
        """Bulk insert quarantined ingestion errors."""
        if not errors:
            return
        for i in range(0, len(errors), chunk_size):
            chunk = errors[i : i + chunk_size]
            self.session.execute(insert(IngestionError), chunk)
        self.session.flush()

    def get_sample_errors(self, dataset_id: str, limit: int = 25) -> list[IngestionError]:
        """Fetch up to `limit` error rows for an uploaded dataset."""
        return list(
            self.session.execute(
                select(IngestionError)
                .where(IngestionError.dataset_id == dataset_id)
                .order_by(IngestionError.line_number.asc())
                .limit(limit)
            )
            .scalars()
            .all()
        )
