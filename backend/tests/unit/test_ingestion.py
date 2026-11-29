"""Unit tests for CSV ingestion, parser, and validator."""

from __future__ import annotations

import pandas as pd
import pytest
from app.api.errors import AppError, ValidationError
from app.ingestion.parser import normalize_header, parse_csv_bytes, sniff_delimiter
from app.ingestion.validator import validate_and_coerce, validate_structure


def test_normalize_header_aliases() -> None:
    """Check that header aliases map correctly to canonical column names."""
    assert normalize_header("User_ID") == "member_id"
    assert normalize_header("activity_id") == "event_id"
    assert normalize_header(" Date ") == "event_date"
    assert normalize_header("interactions") == "interaction_count"
    assert normalize_header("is_attended") == "attended"
    assert normalize_header("is_registered") == "registered"
    assert normalize_header("category") == "event_type"
    assert normalize_header("duration") == "duration_minutes"
    # BOM stripping
    assert normalize_header("\ufeffmember_id") == "member_id"


def test_sniff_delimiter_comma_and_semicolon() -> None:
    """Sniffer correctly differentiates comma vs semicolon."""
    comma_csv = b"member_id,event_id,event_date,attended\nM1,E1,2026-01-01,true"
    semi_csv = b"member_id;event_id;event_date;attended\nM1;E1;2026-01-01;true"
    assert sniff_delimiter(comma_csv) == ","
    assert sniff_delimiter(semi_csv) == ";"


def test_parse_csv_bytes_empty_and_no_rows() -> None:
    """Empty or header-only CSVs raise expected AppErrors."""
    with pytest.raises(AppError) as exc_empty:
        parse_csv_bytes(b"")
    assert exc_empty.value.code == "EMPTY_FILE"

    with pytest.raises(AppError) as exc_no_rows:
        parse_csv_bytes(b"member_id,event_id,event_date,attended\n")
    assert exc_no_rows.value.code == "NO_DATA_ROWS"


def test_validate_structure_missing_required() -> None:
    """Structure check rejects missing core and missing metric columns."""
    df_missing_core = pd.DataFrame(
        {"member_id": ["M1"], "event_date": ["2026-01-01"], "attended": ["true"]}
    )
    with pytest.raises(ValidationError) as exc:
        validate_structure(df_missing_core)
    assert exc.value.code == "MISSING_REQUIRED_COLUMNS"

    df_no_metrics = pd.DataFrame(
        {"member_id": ["M1"], "event_id": ["E1"], "event_date": ["2026-01-01"]}
    )
    with pytest.raises(ValidationError) as exc_metric:
        validate_structure(df_no_metrics)
    assert exc_metric.value.code == "MISSING_METRIC_COLUMN"


def test_validate_and_coerce_quarantine() -> None:
    """Row validation coerces valid rows and quarantines bad rows into error list."""
    csv_data = (
        b"member_id,event_id,event_date,attended,interaction_count\n"
        b"M001,E001,2026-01-15,true,5\n"
        b"M002,E001,invalid-date,true,3\n"
        b"M003,E001,2026-01-15,true,-2\n"
        b",E002,2026-01-20,false,0\n"
        b"M005,E002,2026-01-20,yes,10\n"
    )

    df = parse_csv_bytes(csv_data)
    result = validate_and_coerce(df, max_reject_ratio=0.70)

    # 2 valid rows: M001 and M005
    assert len(result.valid_records) == 2
    assert result.valid_records[0]["member_id"] == "M001"
    assert result.valid_records[0]["interaction_count"] == 5
    assert result.valid_records[0]["attended"] is True

    # 3 quarantined rows
    assert len(result.errors) == 3
    error_cols = [e["column"] for e in result.errors]
    assert "event_date" in error_cols
    assert "interaction_count" in error_cols
    assert "member_id" in error_cols


def test_validate_and_coerce_reject_ratio_threshold() -> None:
    """Uploads with reject ratio > max_reject_ratio are completely rejected."""
    csv_data = (
        b"member_id,event_id,event_date,attended\n"
        b"M001,E001,bad-date,true\n"
        b"M002,E001,bad-date,true\n"
        b"M003,E001,2026-01-15,true\n"
    )

    df = parse_csv_bytes(csv_data)
    # 2 of 3 rows fail = 66.7% > 20%
    with pytest.raises(ValidationError) as exc:
        validate_and_coerce(df, max_reject_ratio=0.20)
    assert exc.value.code == "TOO_MANY_ROW_ERRORS"
