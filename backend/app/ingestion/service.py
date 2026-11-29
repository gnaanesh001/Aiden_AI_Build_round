"""Ingestion orchestration service coordinating hash, parse, validation, and bulk insert."""

from __future__ import annotations

import datetime
import hashlib
import uuid
from typing import Any

from app.api.errors import FileTooLargeError, UnsupportedMediaError
from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.models import Dataset
from app.db.repositories import DatasetRepository
from app.ingestion.parser import parse_csv_bytes
from app.ingestion.validator import validate_and_coerce
from sqlalchemy.orm import Session

logger = get_logger("ingestion")


class IngestionOutcome:
    """Result of an ingestion operation."""

    def __init__(
        self,
        dataset: Dataset,
        deduplicated: bool,
        rows_ingested: int,
        rows_rejected: int,
        error_sample: list[dict[str, Any]],
    ) -> None:
        self.dataset = dataset
        self.deduplicated = deduplicated
        self.rows_ingested = rows_ingested
        self.rows_rejected = rows_rejected
        self.error_sample = error_sample


class IngestionService:
    """Handles end-to-end processing of uploaded engagement CSV files."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.repo = DatasetRepository(session)
        self.settings = get_settings()

    def process_file(
        self,
        filename: str,
        content: bytes,
        custom_name: str | None = None,
    ) -> IngestionOutcome:
        """Validate, parse, deduplicate, and persist uploaded CSV data."""
        # 1. File extension and MIME validation
        lower_name = filename.lower()
        if not lower_name.endswith(".csv"):
            raise UnsupportedMediaError(filename)

        # 2. File size validation
        if len(content) > self.settings.max_upload_bytes:
            raise FileTooLargeError(self.settings.MAX_UPLOAD_MB)

        # 3. Compute content SHA256 for idempotency
        content_sha256 = hashlib.sha256(content).hexdigest()

        # Check if identical content was already uploaded
        existing = self.repo.get_by_sha256(content_sha256)
        if existing is not None:
            logger.info(
                "Dataset upload deduplicated: %s (sha: %s)", existing.id, content_sha256[:8]
            )
            errors = self.repo.get_sample_errors(existing.id, limit=25)
            error_sample = [
                {
                    "line_number": err.line_number,
                    "column": err.column,
                    "reason": err.reason,
                    "raw_value": err.raw_value,
                }
                for err in errors
            ]
            return IngestionOutcome(
                dataset=existing,
                deduplicated=True,
                rows_ingested=existing.row_count,
                rows_rejected=existing.rejected_row_count,
                error_sample=error_sample,
            )

        # 4. Parse CSV
        df = parse_csv_bytes(content)

        # 5. Validate & coerce rows
        val_result = validate_and_coerce(df, max_reject_ratio=self.settings.MAX_REJECT_RATIO)

        dataset_id = str(uuid.uuid4())
        name = (
            custom_name.strip()
            if custom_name and custom_name.strip()
            else filename.rsplit(".", 1)[0]
        )
        rejected_count = len({e["line_number"] for e in val_result.errors})
        status = "partial" if rejected_count > 0 else "ready"

        # 6. Create Dataset record
        dataset = Dataset(
            id=dataset_id,
            name=name,
            original_filename=filename,
            content_sha256=content_sha256,
            uploaded_at=datetime.datetime.now(datetime.UTC),
            row_count=len(val_result.valid_records),
            rejected_row_count=rejected_count,
            date_min=val_result.date_min,
            date_max=val_result.date_max,
            status=status,
        )

        try:
            self.repo.create(dataset)

            # Assign dataset_id to records
            for rec in val_result.valid_records:
                rec["dataset_id"] = dataset_id

            # Assign dataset_id to quarantined error records
            for err in val_result.errors:
                err["dataset_id"] = dataset_id

            # Bulk insert using SQLAlchemy Core
            self.repo.bulk_insert_records(val_result.valid_records)
            self.repo.bulk_insert_errors(val_result.errors)

            self.session.commit()
            logger.info(
                "Dataset %s successfully ingested: %d valid rows, %d rejected",
                dataset_id,
                len(val_result.valid_records),
                rejected_count,
            )
        except Exception:
            self.session.rollback()
            raise

        error_sample = val_result.errors[:25]
        return IngestionOutcome(
            dataset=dataset,
            deduplicated=False,
            rows_ingested=len(val_result.valid_records),
            rows_rejected=rejected_count,
            error_sample=error_sample,
        )
