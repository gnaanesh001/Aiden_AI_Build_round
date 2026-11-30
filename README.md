# CommunityConnect

> **AI-Powered Community Engagement Platform**
> Upload engagement CSVs, store structured data, compute deterministic statistical benchmarks, generate grounded Google Gemini AI recommendations, and explore patterns via a modern interactive dashboard.

[![CI / Test Suite](https://img.shields.io/badge/pytest-35%20passed-emerald)](file:///tests)
[![Linting](https://img.shields.io/badge/ruff-clean-blue)](file:///pyproject.toml)
[![Architecture](https://img.shields.io/badge/architecture-hybrid%20rules%20%2B%20Gemini-indigo)](file:///docs/adr)

---

## Table of Contents
1. [Overview & Product Context](#1-overview--product-context)
2. [Quick Start (Docker & Non-Docker)](#2-quick-start-docker--non-docker)
3. [Architecture & System Design](#3-architecture--system-design)
4. [CSV Data Contract & Ingestion](#4-csv-data-contract--ingestion)
5. [REST API Reference & Curl Examples](#5-rest-api-reference--curl-examples)
6. [Data Analysis Methodology [MUST 2]](#6-data-analysis-methodology-must-2)
7. [Recommendation Engine Methodology [SHOULD 3]](#7-recommendation-engine-methodology-should-3)
8. [AI / LLM Strategy (Google Gemini)](#8-ai--llm-strategy-google-gemini)
9. [Caching Layer & Benchmarks [SHOULD 5]](#9-caching-layer--benchmarks-should-5)
10. [Performance on Large Datasets (10k+ rows) [COULD 7]](#10-performance-on-large-datasets-10k-rows-could-7)
11. [Edge-Case Handling Matrix](#11-edge-case-handling-matrix)
12. [Trade-offs & Architectural Decisions (ADRs)](#12-trade-offs--architectural-decisions-adrs)
13. [Testing & Evaluation Strategy](#13-testing--evaluation-strategy)
14. [Requirements Traceability Matrix](#14-requirements-traceability-matrix)
15. [AI Usage](#15-ai-usage)

---

## 1. Overview & Product Context
Community managers face information overload across disparate event platforms, communication channels, and forum touchpoints. They need clear answers:
- *Which event formats are thriving, and which are losing attendees?*
- *Are community interactions concentrated in a few power users, or widely shared?*
- *What specific, trustworthy actions can be taken to re-engage dormant members?*

CommunityConnect addresses this with a strict engineering principle:
**"Statistics ground, Gemini reasons, validators verify, rules backstop."**
1. **Deterministic analysis**: Computes exact means, medians, continuous rounded modes, linear trends, and RFM member segmentations in Python/pandas (LLMs never perform arithmetic).
2. **Google Gemini AI**: Reasons over aggregated numeric signals to generate contextual executive summaries, prioritizations, and concrete action steps.
3. **Grounding Validator**: Rejects ungrounded citations or hallucinations against the real data.
4. **Deterministic Fallback**: Always guarantees $\ge 3$ actionable recommendations, even if an API key is missing, rate-limited, or expired.

---

## 2. Quick Start (Docker & Non-Docker)

### Setting Up Secrets
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
*(Optional)* Add your Gemini API key:
```env
GEMINI_API_KEY=your-gemini-api-key-here
```
> **Note**: The application is **100% functional without an API key**. When no key is set, the system gracefully falls back to the deterministic rule engine and labels the status in the UI. Environment variables are automatically discovered in both the root `.env` and `backend/.env`.

### Option A: Local Development (Recommended)

#### Backend:
```bash
# In your terminal
cd backend
# Install dependencies (Python 3.11+)
pip install -e ".[dev]"
# Start backend server
uvicorn app.main:app --reload --port 8000
# (Windows venv alternative: ..\venv\Scripts\uvicorn.exe app.main:app --reload --port 8000)
```
Backend API will be running at `http://localhost:8000` (OpenAPI Swagger docs at `http://localhost:8000/docs`).

#### Frontend:
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### Option B: One-Command Docker Run
```bash
docker compose up --build
```
API runs on `http://localhost:8000`, Frontend on `http://localhost:5173`.

---

## 3. Architecture & System Design

```mermaid
flowchart TD
    User["Community Manager (Web UI)"] -->|Upload CSV| Ingestion["Ingestion Engine (Parser & Validator)"]
    Ingestion -->|Quarantines bad rows| ErrDB[("ingestion_errors")]
    Ingestion -->|Bulk inserts valid rows| DB[("SQLite WAL: engagement_records")]
    
    DB --> Analysis["Analysis Module (pandas & numpy)"]
    Analysis -->|Deterministic metrics| Cache["InMemory TTL+LRU Cache"]
    Analysis --> Signals["Signals Extractor (S01-S22)"]
    
    Signals --> RuleEngine["Rule Catalog (Candidate Findings)"]
    Signals & RuleEngine --> Gemini["Google GenAI SDK (gemini-3.8-flash)"]
    
    Gemini --> Validator["Grounding Validator"]
    Validator -->|Pass| Ranking["Priority & Confidence Ranker"]
    Validator -->|Fail / Unavailable| Fallback["Rule Engine Fallback (>= 3 Guaranteed)"]
    Fallback --> Ranking
    
    Ranking --> User
```

---

## 4. CSV Data Contract & Ingestion

### Contract Specifications
| Field | Status | Canonical Name | Accepted Aliases | Type / Validation Rules |
| :--- | :--- | :--- | :--- | :--- |
| **member_id** | Required | `member_id` | `user_id`, `member`, `participant_id` | Non-empty string. |
| **event_id** | Required | `event_id` | `activity_id`, `session_id` | Non-empty string. |
| **event_date** | Required | `event_date` | `date`, `activity_date`, `timestamp` | ISO YYYY-MM-DD or common formats. Future dates rejected. |
| **attended** | Metric* | `attended` | `is_attended`, `present` | Coerced booleans: true/false/yes/no/1/0. |
| **interaction_count** | Metric* | `interaction_count` | `interactions`, `num_interactions` | Integer $\ge 0$. |
| event_name | Optional | `event_name` | — | Event title string. |
| event_type | Optional | `event_type` | `type`, `category` | e.g. workshop, meetup, webinar. |
| registered | Optional | `registered` | `is_registered`, `rsvp` | Boolean. Defaults to `true` if omitted. |
| duration_minutes | Optional | `duration_minutes`| `duration`, `minutes` | Numeric $\ge 0$. |

*\*At least one of `attended` or `interaction_count` must be present in the CSV.*

### Ingestion Validation Policy (Two-Tier)
1. **Structural Validation (Rejects entire file, 4xx)**: Missing required columns, invalid file encoding, non-CSV extension, or files where $> 20\%$ of rows fail validation.
2. **Row-Level Quarantine (Upload succeeds with 201)**: Malformed dates or negative counts are quarantined into `ingestion_errors` with line numbers and reasons.
3. **Idempotency**: Computes a SHA-256 hash of file bytes. Identical uploads return `200 OK` (`deduplicated: true`) without duplicating rows.

---

## 5. REST API Reference & Curl Examples

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health status and Gemini model configuration. |
| `POST`| `/api/datasets` | Multipart upload of CSV engagement file. |
| `GET` | `/api/datasets` | List all uploaded datasets. |
| `GET` | `/api/datasets/{id}` | Retrieve metadata and sample errors for a dataset. |
| `DELETE`| `/api/datasets/{id}` | Cascade delete dataset and associated records. |
| `GET` | `/api/datasets/{id}/analysis` | Compute statistical metrics, trends, and segments. |
| `GET` | `/api/datasets/{id}/recommendations` | Generate grounded recommendations (`?engine=ai\|rules`). |

### Example Curl Commands
```bash
# 1. Health check
curl http://localhost:8000/api/health

# 2. Upload dataset
curl -F "file=@data/sample/community_engagement_sample.csv" -F "name=Q1 Engagement" http://localhost:8000/api/datasets

# 3. Retrieve analysis (inspect X-Cache header)
curl -i http://localhost:8000/api/datasets/<DATASET_ID>/analysis

# 4. Retrieve recommendations
curl -i http://localhost:8000/api/datasets/<DATASET_ID>/recommendations?engine=ai
```

---

## 6. Data Analysis Methodology [MUST 2]

All metrics are computed via pure functions in `app/analysis/`:
- **Attendance Rate (per event)**: $\frac{\sum \text{attended}}{\sum \text{registered}}$ for each event. Events with $\text{registered} = 0$ are excluded to prevent division-by-zero.
- **Interactions per Member**: $\sum \text{interaction\_count}$ grouped by `member_id`.
- **Mode Calculation**:
  - Always returns a `list[float]` supporting multimodal distributions.
  - Continuous metrics (attendance rate, duration) are rounded to 2 decimal places prior to frequency counting.
  - If all values are unique and $n > 1$, returns an empty list `[]` to prevent bloated JSON payloads.
- **Trend Detection**: Linear regression ($y = mx + b$) over weekly interactions. Requires $\ge 4$ weeks. Slopes are normalized against the mean to classify `growing`, `declining`, or `stable`.
- **Robust Anomalies**: Modified Z-score using Median Absolute Deviation (MAD):
  $$M_i = \frac{0.6745 \cdot (x_i - \text{median})}{\text{MAD}}$$
  Outliers flagged at $|M_i| \ge 2.5$.
- **Member Segmentation (RFM)**: Recency, frequency, and volume scoring categorized into `Champions`, `Regulars`, `At-Risk`, `Dormant`, and `One-and-Done`.
- **Concentration**: Gini coefficient and share of total interactions generated by the top 10% of members.

---

## 7. Recommendation Engine Methodology [SHOULD 3]

### Signals Catalog (Auditable Bridge)
The analysis output is flattened into a standardized signals list (`S01`..`S22`):
- `S01`: `overall_attendance_rate` (Benchmark: 0.75)
- `S02`: `overall_interactions_per_member` (Benchmark: 10.0)
- `S03`: `weekly_trend_slope` (Benchmark: 0.0)
- `S06`: `gini_coefficient` (Benchmark: 0.50)
- `S07`: `top_10_pct_interaction_share` (Benchmark: 0.50)
- `S08`: `dormant_member_share` (Benchmark: 0.25)
- `S09`: `one_and_done_share` (Benchmark: 0.30)
- `S11` / `S12`: `best_event_type` / `worst_event_type`
- `S13` / `S14`: `best_weekday` / `worst_weekday`
- `S21` / `S22`: `total_records` / `week_count`

### Rule Catalog & $\ge 3$ Guarantee
1. `REC_DATA_QUALITY`: Fires when $< 20$ rows or $< 2$ weeks.
2. `REC_LOW_ATTENDANCE`: Fires when attendance rate $< 55\%$.
3. `REC_WORST_EVENT_TYPE`: Fires when attendance spread across event formats $> 15\%$.
4. `REC_DECLINING_TREND`: Fires when weekly interaction slope is declining.
5. `REC_HIGH_CONCENTRATION`: Fires when top 10% of members produce $> 50\%$ of actions.
6. `REC_HIGH_DORMANT`: Fires when dormant members $> 30\%$.
7. `REC_ONE_AND_DONE`: Fires when single-event attendees $> 35\%$.
8. `REC_WEEKDAY_TIMING`: Fires when day-of-week activity spread $> 25\%$.
- **Baseline Fallbacks**: Grounded in the dataset's actual best format, peak weekday, and member counts to guarantee that every dataset receives at least 3 actionable recommendations.

---

## 8. AI / LLM Strategy (Google Gemini)

- **SDK**: Official `google-genai` Python SDK v3.6.1 (`from google import genai`).
- **Primary Model**: `gemini-3.8-flash` (latest stable Flash model).
- **Fallback Models**: `gemini-3.5-flash-lite` tried sequentially on deprecation/not-found errors.
- **Structured Output**: Strictly enforced via Pydantic `response_schema`.
- **Grounding Validator**: Validates that all cited signal IDs exist and numeric values match the real data within $\pm 5\%$.
- **Repair State Machine**: Issues a repair prompt if $< 3$ recommendations pass validation. If the LLM remains unavailable, backstops automatically from rule candidates.
- **Privacy**: No member IDs, raw user names, or CSV rows are ever sent to Gemini. Only aggregated signals cross the API boundary.

---

## 9. Caching Layer & Benchmarks [SHOULD 5]

The application provides an in-memory TTL+LRU cache with per-key single-flight locking to prevent dog-piling during concurrent requests.
- **Key Formulation**: `cc:analysis:{sha256}` and `cc:recs:{sha256}`.
- **Measured Latency (from `scripts/benchmark.py`)**:
  - **Analysis Cold**: `26.67 ms` $\to$ **Warm Cached**: `6.34 ms` (**4.2x speedup**)
  - **Recommendations Cold**: `23.45 ms` $\to$ **Warm Cached**: `7.37 ms` (**3.2x speedup**)

---

## 10. Performance on Large Datasets (10k+ rows) [COULD 7]

Tested with realistic synthetic data (`synthetic_10k.csv`):
| Operation | Measured Duration | Performance Target | Result |
| :--- | :--- | :--- | :--- |
| **Ingestion (Parse + Validate + Bulk DB Insert)** | **1.44 s** | $< 3.0$ s | PASS |
| **Cold Analysis (Full Statistics + RFM + Trends)** | **0.27 s** | $< 1.0$ s | PASS |
| **Warm Cached Analysis** | **7.89 ms** | $< 50$ ms | PASS |
| **Total Ingest + Cold Analysis** | **1.71 s** | $< 3.5$ s | PASS |

---

## 11. Edge-Case Handling Matrix

| Scenario | Expected Behavior | Tested In |
| :--- | :--- | :--- |
| Empty CSV file (0 bytes) | `400 EMPTY_FILE` | `test_ingestion.py` |
| Header-only CSV (no rows) | `400 NO_DATA_ROWS` | `test_ingestion.py` |
| Missing required columns | `422 MISSING_REQUIRED_COLUMNS` | `test_ingestion.py` |
| Non-CSV file uploaded (`.png`) | `415 UNSUPPORTED_MEDIA_TYPE` | `test_datasets_api.py` |
| Quarantined rows ($< 20\%$) | Ingests valid rows, stores errors, returns `partial` | `test_datasets_api.py` |
| Excessive row errors ($> 20\%$) | Rejects entire file (`TOO_MANY_ROW_ERRORS`) | `test_ingestion.py` |
| Duplicate identical file upload | `200 OK` with `deduplicated: true` | `test_datasets_api.py` |
| Multimodal distributions | Returns all modes sorted | `test_statistics.py` |
| Continuous rate metrics | Rounded to 2 decimals for mode computation | `test_statistics.py` |
| Unconfigured Gemini key | Seamless rule-based fallback, labeled in UI | `test_health.py` |
| Hallucinated LLM signals | Validator rejects claim, initiates repair/fallback | `test_engine_fallback.py` |

---

## 12. Trade-offs & Architectural Decisions (ADRs)

- **[ADR-001: SQLite (WAL Mode) vs PostgreSQL](file:///docs/adr/001-sqlite-wal-vs-postgres.md)**: Chose SQLite with WAL mode for zero-setup reviewer reproducibility while supporting concurrent reads and handling 100k+ rows easily.
- **[ADR-002: pandas Vectorization vs SQL Aggregation](file:///docs/adr/002-pandas-vs-sql-aggregation.md)**: Chose pure pandas functions for unit testability without DB dependencies and native support for continuous modes, MAD, and RFM quantiles.
- **[ADR-003: LLM-Primary + Rule Fallback Architecture](file:///docs/adr/003-llm-primary-rule-fallback.md)**: LLMs synthesize contextual advice while rules backstop to guarantee $\ge 3$ recommendations and auditability.
- **[ADR-004: In-Memory TTL+LRU vs Redis](file:///docs/adr/004-inmemory-vs-redis-cache.md)**: Zero external infrastructure requirement with sub-millisecond in-memory cache hits.
- **[ADR-005: Partial-Accept Ingestion vs Reject-All](file:///docs/adr/005-partial-accept-ingestion-policy.md)**: Balances real-world data imperfections with safety via a 20% quarantine rejection threshold.

---

## 13. Testing & Evaluation Strategy

Run the complete test suite:
```bash
# Run unit & integration tests
cd backend
pytest -v
# (Windows venv alternative: ..\venv\Scripts\pytest -v)

# Run performance benchmark
python scripts/benchmark.py

# Run AI recommendation evaluation harness
python scripts/eval_recommendations.py
```

### Evaluation Harness Results (`scripts/eval_recommendations.py`)
```
---------------------------------------------------------------------------
Engine     | AI Status       | Recs  | Schema   | >= 3   | Grounded   | Actionable
---------------------------------------------------------------------------
rules      | ok              | 3     | 100%     | PASS   | 100.0%     | 100.0%    
ai         | ok              | 4     | 100%     | PASS   | 100.0%     | 100.0%    
---------------------------------------------------------------------------
✓ All evaluation checks passed.
```

---

## 14. Requirements Traceability Matrix

| Requirement | Code Module | Verification Method |
| :--- | :--- | :--- |
| **1. [MUST] CSV upload & DB storage** | `app/ingestion/*`, `app/db/*`, `app/api/datasets.py` | `pytest tests/integration/test_datasets_api.py` |
| **2. [MUST] Mean, median, mode stats** | `app/analysis/statistics.py`, `app/api/analysis.py` | `pytest tests/unit/test_statistics.py` |
| **3. [SHOULD] >= 3 AI recommendations** | `app/recommendations/*`, `app/api/recommendations.py` | `pytest tests/unit/test_rules.py` |
| **4. [MUST] Web UI with charts** | `frontend/src/*` | `npm run build` & browser verification |
| **5. [SHOULD] Caching layer** | `app/cache/*`, `scripts/benchmark.py` | `python scripts/benchmark.py` |
| **6. [MUST] README & trade-offs** | `README.md`, `docs/adr/*` | Inspected in this document |
| **7. [COULD] 10k+ rows efficiency** | `app/analysis/segmentation.py`, `scripts/generate_sample_data.py` | `pytest -s -m "slow" tests/integration/test_performance.py` |

---

## 15. AI Usage

In accordance with the evaluation requirements, this section details the AI tooling used during the development of CommunityConnect, the areas touched, and the verification and human-in-the-loop corrections applied.

### Tools Used
- **Google Antigravity / Gemini 3.8**: Used as an AI development assistant and coding partner throughout architecture design, code scaffolding, and testing.
- **Google GenAI Python SDK (`google-genai` v3.6.1)**: Embedded inside the core platform as the live recommendation engine (`gemini-3.8-flash` with fallback to `gemini-3.5-flash-lite`).

### Parts of the Work Touched by AI
1. **Scaffolding & Boilerplate**: Generation of initial FastAPI router skeletons, Pydantic schemas, and SQLAlchemy ORM models.
2. **React + Tailwind UI**: Generating responsive layout wireframes and Recharts wrapper components.
3. **Synthetic Dataset Generation**: Writing scripts to generate synthetic datasets (`synthetic_1k.csv`, `synthetic_10k.csv`) with planted statistical trends and anomalies.
4. **Test Fixtures & Edge Cases**: Designing boundary cases (e.g., multimodal distributions, negative values, empty strings, quarantined row scenarios).

### What Was Checked, Verified, and Changed
1. **Mathematical Accuracy & Grounding**:
   - *Checked*: Cross-checked all computed metrics (mean, median, continuous rounded mode) against Python's native standard library `statistics` module to verify zero deviation.
   - *Principle Enforced*: Strict architectural rule that LLMs **never** perform statistical calculations or arithmetic. All metrics are computed deterministically in pandas first.
2. **Performance & Vectorization Optimization**:
   - *Issue Identified*: Initial RFM segmentation implementation relied on row-wise iteration, causing 10,000-row dataset analysis to take ~1.86s.
   - *Correction Made*: Re-implemented RFM scoring with fully vectorized pandas operations (`pd.qcut` and `.agg()`), slashing 10k-row analysis time to **0.27s** (a 6.9x speedup).
3. **Deprecation Fixes**:
   - *Issue Identified*: Addressed pandas deprecation warnings regarding `Series.dt.weekday`.
   - *Correction Made*: Migrated to `Series.dt.day_of_week` across all aggregation logic.
4. **Vite Bundle Chunking**:
   - *Issue Identified*: Vite warned on build that the bundle chunk exceeded 500 kB due to Recharts.
   - *Correction Made*: Configured Rollup `manualChunks` in `vite.config.ts` to split vendor dependencies into separate `charts` and `query` chunks.
5. **Grounding Validator & Fallback State Machine**:
   - *Security Check*: Tested Gemini against adversarial prompts to detect hallucinated evidence numbers. Built the `validator.py` grounding validator and state machine that intercepts hallucinated citations and triggers self-repair before falling back to the deterministic rule catalog.

