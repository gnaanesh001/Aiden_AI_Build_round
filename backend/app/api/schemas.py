"""Pydantic schemas for datasets and ingestion responses."""

from __future__ import annotations

import datetime

from pydantic import BaseModel, Field


class IngestionErrorItem(BaseModel):
    """Quarantined row validation error sample."""

    line_number: int
    column: str
    reason: str
    raw_value: str | None = None


class DatasetSummary(BaseModel):
    """Metadata summary of an uploaded dataset."""

    id: str
    name: str
    original_filename: str
    content_sha256: str
    uploaded_at: datetime.datetime
    row_count: int
    rejected_row_count: int
    date_min: datetime.date | None = None
    date_max: datetime.date | None = None
    status: str


class DatasetUploadResponse(BaseModel):
    """Response returned upon successful CSV upload."""

    dataset: DatasetSummary
    deduplicated: bool = False
    rows_ingested: int
    rows_rejected: int
    error_sample: list[IngestionErrorItem] = Field(default_factory=list)


class DatasetListResponse(BaseModel):
    """Response for listing all uploaded datasets."""

    datasets: list[DatasetSummary]
    total: int


class DatasetDetailResponse(BaseModel):
    """Detailed response for a single dataset including error samples."""

    dataset: DatasetSummary
    error_sample: list[IngestionErrorItem] = Field(default_factory=list)
