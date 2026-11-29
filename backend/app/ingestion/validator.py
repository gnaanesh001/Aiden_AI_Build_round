"""Vectorized data validation and type coercion for engagement CSVs.

Applies two-tier validation:
- Structural check: verifies required columns exist.
- Row-level checks: coerces types, quarantines invalid rows with line numbers.
"""

from __future__ import annotations

import datetime
from typing import Any

import pandas as pd
from app.api.errors import ValidationError
from app.ingestion.contract import CORE_REQUIRED_COLUMNS, METRIC_REQUIRED_COLUMNS


def validate_structure(df: pd.DataFrame) -> None:
    """Ensure mandatory columns are present."""
    cols = set(df.columns)
    missing_core = CORE_REQUIRED_COLUMNS - cols
    if missing_core:
        raise ValidationError(
            code="MISSING_REQUIRED_COLUMNS",
            message=f"Missing required columns: {sorted(missing_core)}",
            details={"missing": list(missing_core), "found": list(cols)},
        )

    has_metric = bool(METRIC_REQUIRED_COLUMNS & cols)
    if not has_metric:
        raise ValidationError(
            code="MISSING_METRIC_COLUMN",
            message="CSV must contain at least one of {'attended', 'interaction_count'}.",
            details={"found": list(cols)},
        )


def coerce_boolean(val: Any) -> bool | None:
    """Coerce string/numeric truthy values to boolean."""
    if pd.isna(val) or val is None or val == "":
        return None
    s = str(val).strip().lower()
    if s in {"1", "true", "yes", "y", "t"}:
        return True
    if s in {"0", "false", "no", "n", "f"}:
        return False
    return None


def parse_date(val: Any, today: datetime.date) -> tuple[datetime.date | None, str | None]:
    """Parse date from common formats with future date guard."""
    if pd.isna(val) or val is None or not str(val).strip():
        return None, "Date is empty"

    s = str(val).strip()
    # Try ISO YYYY-MM-DD
    parsed_date: datetime.date | None = None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%d-%m-%Y"):
        try:
            parsed_date = datetime.datetime.strptime(s.split("T")[0], fmt).date()
            break
        except ValueError:
            continue

    if parsed_date is None:
        # Fallback to pandas to_datetime
        try:
            ts = pd.to_datetime(s, errors="raise")
            parsed_date = ts.date()
        except Exception:
            return None, f"Unparseable date format '{s}'"

    # Future date check: today + 1 day tolerance
    max_allowed = today + datetime.timedelta(days=1)
    if parsed_date > max_allowed:
        return None, f"Future date '{parsed_date}' is not allowed"

    return parsed_date, None


class ValidationResult:
    """Holds parsed valid records and quarantined ingestion error records."""

    def __init__(
        self,
        valid_records: list[dict[str, Any]],
        errors: list[dict[str, Any]],
        date_min: datetime.date | None,
        date_max: datetime.date | None,
    ) -> None:
        self.valid_records = valid_records
        self.errors = errors
        self.date_min = date_min
        self.date_max = date_max


def validate_and_coerce(df: pd.DataFrame, max_reject_ratio: float = 0.20) -> ValidationResult:
    """Validate DataFrame rows, coercing types and collecting quarantined rows."""
    validate_structure(df)

    today = datetime.datetime.now(datetime.UTC).date()
    valid_records: list[dict[str, Any]] = []
    quarantined_errors: list[dict[str, Any]] = []

    has_registered = "registered" in df.columns
    has_attended = "attended" in df.columns
    has_interactions = "interaction_count" in df.columns
    has_duration = "duration_minutes" in df.columns

    date_min: datetime.date | None = None
    date_max: datetime.date | None = None

    # Line number is 2-based (line 1 is header)
    for idx, row in df.iterrows():
        line_no = idx + 2  # type: ignore
        row_failed = False

        # 1. member_id check
        member_id = str(row.get("member_id", "")).strip() if pd.notna(row.get("member_id")) else ""
        if not member_id:
            quarantined_errors.append(
                {
                    "line_number": line_no,
                    "column": "member_id",
                    "reason": "Missing or blank member_id",
                    "raw_value": str(row.get("member_id")),
                }
            )
            row_failed = True

        # 2. event_id check
        event_id = str(row.get("event_id", "")).strip() if pd.notna(row.get("event_id")) else ""
        if not event_id:
            quarantined_errors.append(
                {
                    "line_number": line_no,
                    "column": "event_id",
                    "reason": "Missing or blank event_id",
                    "raw_value": str(row.get("event_id")),
                }
            )
            row_failed = True

        # 3. event_date check
        raw_date = row.get("event_date")
        parsed_d, date_err = parse_date(raw_date, today)
        if date_err or parsed_d is None:
            quarantined_errors.append(
                {
                    "line_number": line_no,
                    "column": "event_date",
                    "reason": date_err or "Invalid date",
                    "raw_value": str(raw_date),
                }
            )
            row_failed = True

        # 4. interaction_count check
        parsed_interactions: int | None = None
        if has_interactions and pd.notna(row.get("interaction_count")):
            raw_int = str(row.get("interaction_count")).strip()
            if raw_int:
                try:
                    fval = float(raw_int)
                    if fval < 0 or not fval.is_integer():
                        quarantined_errors.append(
                            {
                                "line_number": line_no,
                                "column": "interaction_count",
                                "reason": "Interaction count must be an integer >= 0",
                                "raw_value": raw_int,
                            }
                        )
                        row_failed = True
                    else:
                        parsed_interactions = int(fval)
                except ValueError:
                    quarantined_errors.append(
                        {
                            "line_number": line_no,
                            "column": "interaction_count",
                            "reason": f"Non-numeric interaction_count '{raw_int}'",
                            "raw_value": raw_int,
                        }
                    )
                    row_failed = True

        # 5. attended check
        parsed_attended: bool | None = None
        if has_attended and pd.notna(row.get("attended")):
            raw_att = str(row.get("attended")).strip()
            if raw_att:
                bval = coerce_boolean(raw_att)
                if bval is None:
                    quarantined_errors.append(
                        {
                            "line_number": line_no,
                            "column": "attended",
                            "reason": f"Invalid boolean value for attended: '{raw_att}'",
                            "raw_value": raw_att,
                        }
                    )
                    row_failed = True
                else:
                    parsed_attended = bval

        # 6. registered check (defaults to True if omitted)
        parsed_registered = True
        if has_registered and pd.notna(row.get("registered")):
            raw_reg = str(row.get("registered")).strip()
            if raw_reg:
                bval = coerce_boolean(raw_reg)
                if bval is None:
                    quarantined_errors.append(
                        {
                            "line_number": line_no,
                            "column": "registered",
                            "reason": f"Invalid boolean value for registered: '{raw_reg}'",
                            "raw_value": raw_reg,
                        }
                    )
                    row_failed = True
                else:
                    parsed_registered = bval
        elif parsed_attended is True:
            parsed_registered = True

        # 7. duration_minutes check
        parsed_duration: float | None = None
        if has_duration and pd.notna(row.get("duration_minutes")):
            raw_dur = str(row.get("duration_minutes")).strip()
            if raw_dur:
                try:
                    fdur = float(raw_dur)
                    if fdur < 0:
                        quarantined_errors.append(
                            {
                                "line_number": line_no,
                                "column": "duration_minutes",
                                "reason": "duration_minutes must be >= 0",
                                "raw_value": raw_dur,
                            }
                        )
                        row_failed = True
                    else:
                        parsed_duration = fdur
                except ValueError:
                    quarantined_errors.append(
                        {
                            "line_number": line_no,
                            "column": "duration_minutes",
                            "reason": f"Non-numeric duration '{raw_dur}'",
                            "raw_value": raw_dur,
                        }
                    )
                    row_failed = True

        if not row_failed and parsed_d is not None:
            if date_min is None or parsed_d < date_min:
                date_min = parsed_d
            if date_max is None or parsed_d > date_max:
                date_max = parsed_d

            record = {
                "member_id": member_id,
                "event_id": event_id,
                "event_name": str(row.get("event_name")).strip()
                if pd.notna(row.get("event_name"))
                else None,
                "event_type": str(row.get("event_type")).strip().lower()
                if pd.notna(row.get("event_type"))
                else None,
                "event_date": parsed_d,
                "registered": parsed_registered,
                "attended": parsed_attended,
                "interaction_count": parsed_interactions,
                "interaction_type": str(row.get("interaction_type")).strip().lower()
                if pd.notna(row.get("interaction_type"))
                else None,
                "channel": str(row.get("channel")).strip().lower()
                if pd.notna(row.get("channel"))
                else None,
                "duration_minutes": parsed_duration,
            }
            valid_records.append(record)

    # Threshold check: reject whole upload if rejected ratio > max_reject_ratio
    total_input_rows = len(df)
    rejected_rows_count = len({e["line_number"] for e in quarantined_errors})
    reject_ratio = rejected_rows_count / total_input_rows if total_input_rows > 0 else 0.0

    if reject_ratio > max_reject_ratio:
        raise ValidationError(
            code="TOO_MANY_ROW_ERRORS",
            message=f"Upload rejected: {rejected_rows_count}/{total_input_rows} rows ({reject_ratio:.1%}) failed validation. Maximum allowed is {max_reject_ratio:.0%}.",
            details={
                "total_rows": total_input_rows,
                "rejected_rows": rejected_rows_count,
                "reject_ratio": round(reject_ratio, 4),
                "sample_errors": quarantined_errors[:10],
            },
        )

    return ValidationResult(
        valid_records=valid_records,
        errors=quarantined_errors,
        date_min=date_min,
        date_max=date_max,
    )
