"""Datasets API router for CSV upload, list, retrieve, and delete."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_ingestion_service
from app.api.errors import NotFoundError
from app.api.schemas import (
    DatasetDetailResponse,
    DatasetListResponse,
    DatasetSummary,
    DatasetUploadResponse,
    IngestionErrorItem,
)
from app.db.repositories import DatasetRepository
from app.db.session import get_db
from app.ingestion.service import IngestionService

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.post(
    "",
    response_model=DatasetUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a community engagement CSV dataset",
)
async def upload_dataset(
    response: Response,
    file: UploadFile = File(...),
    name: str | None = Form(None),
    ingestion_service: IngestionService = Depends(get_ingestion_service),
) -> DatasetUploadResponse:
    """Upload, validate, and store a community engagement CSV file.

    Returns 201 Created for new uploads, or 200 OK if identical content
    (matching SHA-256) was already uploaded.
    """
    content = await file.read()
    filename = file.filename or "upload.csv"

    outcome = ingestion_service.process_file(
        filename=filename,
        content=content,
        custom_name=name,
    )

    if outcome.deduplicated:
        response.status_code = status.HTTP_200_OK

    return DatasetUploadResponse(
        dataset=DatasetSummary(
            id=outcome.dataset.id,
            name=outcome.dataset.name,
            original_filename=outcome.dataset.original_filename,
            content_sha256=outcome.dataset.content_sha256,
            uploaded_at=outcome.dataset.uploaded_at,
            row_count=outcome.dataset.row_count,
            rejected_row_count=outcome.dataset.rejected_row_count,
            date_min=outcome.dataset.date_min,
            date_max=outcome.dataset.date_max,
            status=outcome.dataset.status,
        ),
        deduplicated=outcome.deduplicated,
        rows_ingested=outcome.rows_ingested,
        rows_rejected=outcome.rows_rejected,
        error_sample=[
            IngestionErrorItem(
                line_number=err["line_number"],
                column=err["column"],
                reason=err["reason"],
                raw_value=err.get("raw_value"),
            )
            for err in outcome.error_sample
        ],
    )


@router.get("", response_model=DatasetListResponse, summary="List all uploaded datasets")
def list_datasets(session: Session = Depends(get_db)) -> DatasetListResponse:
    """Retrieve all datasets ordered by upload date descending."""
    repo = DatasetRepository(session)
    datasets = repo.list_all()
    summaries = [
        DatasetSummary(
            id=d.id,
            name=d.name,
            original_filename=d.original_filename,
            content_sha256=d.content_sha256,
            uploaded_at=d.uploaded_at,
            row_count=d.row_count,
            rejected_row_count=d.rejected_row_count,
            date_min=d.date_min,
            date_max=d.date_max,
            status=d.status,
        )
        for d in datasets
    ]
    return DatasetListResponse(datasets=summaries, total=len(summaries))


@router.get("/{dataset_id}", response_model=DatasetDetailResponse, summary="Get dataset metadata")
def get_dataset(dataset_id: str, session: Session = Depends(get_db)) -> DatasetDetailResponse:
    """Retrieve a single dataset by ID along with sample ingestion errors."""
    repo = DatasetRepository(session)
    dataset = repo.get_by_id(dataset_id)
    if dataset is None:
        raise NotFoundError("Dataset", dataset_id)

    errors = repo.get_sample_errors(dataset_id, limit=50)
    error_items = [
        IngestionErrorItem(
            line_number=err.line_number,
            column=err.column,
            reason=err.reason,
            raw_value=err.raw_value,
        )
        for err in errors
    ]

    return DatasetDetailResponse(
        dataset=DatasetSummary(
            id=dataset.id,
            name=dataset.name,
            original_filename=dataset.original_filename,
            content_sha256=dataset.content_sha256,
            uploaded_at=dataset.uploaded_at,
            row_count=dataset.row_count,
            rejected_row_count=dataset.rejected_row_count,
            date_min=dataset.date_min,
            date_max=dataset.date_max,
            status=dataset.status,
        ),
        error_sample=error_items,
    )


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a dataset")
def delete_dataset(dataset_id: str, session: Session = Depends(get_db)) -> None:
    """Delete a dataset and all associated engagement records and errors."""
    repo = DatasetRepository(session)
    dataset = repo.get_by_id(dataset_id)
    if dataset is None:
        raise NotFoundError("Dataset", dataset_id)

    repo.delete(dataset)
    session.commit()
