# ADR-001: SQLite (WAL mode) vs PostgreSQL

## Status
Accepted

## Context
We need a relational database for storing engagement datasets, records, and ingestion errors. The options considered are SQLite with WAL mode and PostgreSQL.

## Decision
Use **SQLite with WAL mode** as the default database.

## Rationale
- **Zero-setup**: No separate database server to install. Reviewers can clone and run immediately.
- **WAL mode**: Enables concurrent reads during writes, adequate for a single-user tool.
- **Sufficient scale**: Handles 100k+ rows comfortably for this use case.
- **Single-file portability**: Easy to inspect with `sqlite3` CLI for verification.

## Trade-offs
- No true concurrent writes (single writer at a time). Acceptable for a tool used by one community manager.
- No built-in full-text search or JSONB. Not needed for our schema.
- For millions of rows or multi-user: migrate to PostgreSQL. The SQLAlchemy ORM layer makes this a configuration change.

## Consequences
- `DATABASE_URL` defaults to `sqlite:///./communityconnect.db`.
- WAL pragma set at engine init. `busy_timeout=5000` handles brief lock contention.
- Schema uses SQLAlchemy Core for bulk inserts (not ORM `.add()` per row).
