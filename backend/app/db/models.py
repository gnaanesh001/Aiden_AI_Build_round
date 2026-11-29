"""SQLAlchemy ORM models for CommunityConnect.

Tables:
- datasets: Uploaded CSV metadata, row counts, content SHA256 for idempotency.
- engagement_records: Structured row-level member engagement facts.
- ingestion_errors: Quarantined rows rejected during validation.
"""

from __future__ import annotations

import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Dataset(Base):
    """Metadata record for an uploaded CSV dataset."""

    __tablename__ = "datasets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_sha256: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    uploaded_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=lambda: datetime.datetime.now(datetime.UTC), nullable=False
    )
    row_count: Mapped[int] = mapped_column(Integer, nullable=False)
    rejected_row_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    date_min: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    date_max: Mapped[datetime.date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="ready", nullable=False)

    __table_args__ = (
        CheckConstraint("row_count >= 0", name="chk_dataset_row_count"),
        CheckConstraint("rejected_row_count >= 0", name="chk_dataset_rejected_count"),
    )

    records: Mapped[list[EngagementRecord]] = relationship(
        "EngagementRecord", back_populates="dataset", cascade="all, delete-orphan", lazy="dynamic"
    )
    errors: Mapped[list[IngestionError]] = relationship(
        "IngestionError", back_populates="dataset", cascade="all, delete-orphan", lazy="dynamic"
    )


class EngagementRecord(Base):
    """Structured engagement record parsed from CSV."""

    __tablename__ = "engagement_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    member_id: Mapped[str] = mapped_column(String(128), nullable=False)
    event_id: Mapped[str] = mapped_column(String(128), nullable=False)
    event_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    event_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    event_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    registered: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    attended: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    interaction_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    interaction_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    channel: Mapped[str | None] = mapped_column(String(64), nullable=True)
    duration_minutes: Mapped[float | None] = mapped_column(Float, nullable=True)

    __table_args__ = (
        CheckConstraint(
            "interaction_count IS NULL OR interaction_count >= 0",
            name="chk_eng_interaction_count",
        ),
        CheckConstraint(
            "duration_minutes IS NULL OR duration_minutes >= 0",
            name="chk_eng_duration_minutes",
        ),
        Index("ix_eng_dataset_date", "dataset_id", "event_date"),
        Index("ix_eng_dataset_member", "dataset_id", "member_id"),
        Index("ix_eng_dataset_event", "dataset_id", "event_id"),
    )

    dataset: Mapped[Dataset] = relationship("Dataset", back_populates="records")


class IngestionError(Base):
    """Quarantined row-level validation errors."""

    __tablename__ = "ingestion_errors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    column: Mapped[str] = mapped_column(String(64), nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    raw_value: Mapped[str | None] = mapped_column(Text, nullable=True)

    dataset: Mapped[Dataset] = relationship("Dataset", back_populates="errors")
