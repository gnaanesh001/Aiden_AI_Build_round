"""CSV file parser with BOM stripping, delimiter sniffing, and normalization."""

from __future__ import annotations

import csv
import io
import re

import pandas as pd
from app.api.errors import AppError, ValidationError
from app.ingestion.contract import ALL_KNOWN_COLUMNS, HEADER_ALIASES


def normalize_header(header: str) -> str:
    """Normalize a CSV header name using snake_case and alias lookup."""
    clean = header.strip().lstrip("\ufeff").lower()
    clean = re.sub(r"[\s\-]+", "_", clean)
    clean = re.sub(r"[^\w]", "", clean)
    return HEADER_ALIASES.get(clean, clean)


def sniff_delimiter(sample_bytes: bytes) -> str:
    """Sniff whether delimiter is comma or semicolon from sample bytes."""
    sample_str = sample_bytes[:8192].decode("utf-8", errors="replace")
    first_line = sample_str.splitlines()[0] if sample_str.splitlines() else ""
    try:
        dialect = csv.Sniffer().sniff(first_line, delimiters=[",", ";"])
        return dialect.delimiter
    except Exception:
        # Count fallback
        comma_count = first_line.count(",")
        semi_count = first_line.count(";")
        return ";" if semi_count > comma_count else ","


def parse_csv_bytes(content: bytes) -> pd.DataFrame:
    """Parse raw bytes into a pandas DataFrame with normalized headers."""
    if not content or len(content.strip()) == 0:
        raise AppError(status_code=400, code="EMPTY_FILE", message="The uploaded file is empty.")

    try:
        content[:8192].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AppError(
            status_code=400,
            code="INVALID_ENCODING",
            message="File must be encoded in valid UTF-8.",
        ) from exc

    delimiter = sniff_delimiter(content)

    try:
        df = pd.read_csv(
            io.BytesIO(content),
            sep=delimiter,
            dtype=str,
            keep_default_na=True,
            skip_blank_lines=True,
            on_bad_lines="error",
            encoding="utf-8-sig",
        )
    except Exception as exc:
        raise ValidationError(
            code="MALFORMED_CSV",
            message=f"Could not parse CSV: {exc}",
        ) from exc

    if df.empty or len(df.columns) == 0:
        raise AppError(
            status_code=400,
            code="NO_DATA_ROWS",
            message="CSV contains headers but no data rows.",
        )

    # Normalize column names
    col_mapping = {col: normalize_header(str(col)) for col in df.columns}
    df = df.rename(columns=col_mapping)

    # Filter out unknown/extra columns or keep them safely
    # We only retain known columns for the structured schema
    valid_cols = [c for c in df.columns if c in ALL_KNOWN_COLUMNS]
    return df[valid_cols]
