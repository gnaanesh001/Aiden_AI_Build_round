# ADR-002: pandas Vectorization vs SQL Aggregation for Analysis

## Status
Accepted

## Context
Computing metrics like mean, median, mode, weekly time-series, MAD-based anomalies, and RFM quantiles requires aggregation. We could do this using complex SQL queries against SQLite or query the raw rows into pandas.

## Decision
Use **pandas with vectorized operations and pure Python helper functions**.

## Rationale
- **Pure and Testable**: All analysis functions accept a `DataFrame` or `Series` and return Python dicts. They are unit-testable without needing a database connection or complex SQL mocking.
- **Statistical Richness**: Computing medians, continuous rounded modes, MAD (Median Absolute Deviation), and Gini coefficients in SQLite SQL is either impossible or requires awkward window functions and custom C extensions. In pandas/numpy, they are 1–2 vectorized lines.
- **Fast at Target Scale**: For 10,000–100,000 rows, loading the indexed rows and aggregating in pandas takes < 0.5s, well within our performance targets.

## Trade-offs
- Memory consumption: all rows for a dataset are loaded into memory during analysis. For 100k rows, this is ~25 MB of RAM—well within laptop memory limits.
- If datasets exceed millions of rows, pre-aggregation in a data warehouse (DuckDB, ClickHouse, or Postgres) or streaming aggregation would be required.
