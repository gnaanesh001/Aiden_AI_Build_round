# ADR-005: Partial-Accept Ingestion Policy vs Reject-All

## Status
Accepted

## Context
Real-world community engagement CSV files frequently contain minor flaws: a malformed date on row 300, a negative count from a typo, or a missing user ID. We need a validation strategy that balances data integrity with user experience.

Two options:
1. **Reject-all (Strict)**: If any row fails validation, abort the entire upload.
2. **Partial-accept with quarantine threshold (Two-tier)**: Validate structure strictly (reject-all if columns missing, empty file, non-CSV); quarantine flawed rows into an `ingestion_errors` table and ingest valid rows. If rejected rows exceed a configurable threshold (default: 20%), reject the entire file.

## Decision
Use **Option 2: Partial-accept with a 20% quarantine threshold**.

## Rationale
- **Resilience**: Community managers should not have to manually clean 1 typo in a 5,000-row export just to get initial insights.
- **Observability**: Quarantined errors are stored with line number, column name, raw value, and reason, and returned in the upload response summary.
- **Safety**: The 20% threshold prevents ingestion of fundamentally broken or mismatched files that happen to pass column header checks.
- **Auditability**: Quarantined errors are linked to the dataset by foreign key and deleted when the dataset is deleted.

## Consequences
- Dataset records track `status` (`ready` vs `partial`), `row_count`, and `rejected_row_count`.
- API response for `POST /api/datasets` includes `rows_ingested`, `rows_rejected`, and `error_sample`.
