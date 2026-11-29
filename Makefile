# ==============================================================================
# CommunityConnect – Makefile
# Targets: setup, dev, test, lint, seed, benchmark, eval, verify
# ==============================================================================

PYTHON   = ..\venv\Scripts\python.exe
PIP      = ..\venv\Scripts\pip.exe
RUFF     = ..\venv\Scripts\ruff.exe
PYTEST   = ..\venv\Scripts\pytest.exe
UVICORN  = ..\venv\Scripts\uvicorn.exe

.PHONY: setup dev test lint seed benchmark eval verify clean

## Install all backend dependencies into the shared venv
setup:
	$(PIP) install -e ".[dev]"

## Run the backend dev server on port 8000
dev:
	cd backend && $(UVICORN) app.main:app --reload --host 0.0.0.0 --port 8000

## Run the full pytest suite (excluding slow tests)
test:
	cd backend && $(PYTEST) -x -q

## Run pytest including slow performance tests
test-all:
	cd backend && $(PYTEST) -x -q -m ""

## Lint and format-check with ruff
lint:
	cd backend && $(RUFF) check app tests
	cd backend && $(RUFF) format --check app tests

## Auto-fix lint issues
lint-fix:
	cd backend && $(RUFF) check --fix app tests
	cd backend && $(RUFF) format app tests

## Generate sample data (1k, 10k, 100k)
seed:
	cd backend && $(PYTHON) scripts/generate_sample_data.py

## Run the caching / latency benchmark
benchmark:
	cd backend && $(PYTHON) scripts/benchmark.py

## Run the AI recommendation evaluation harness
eval:
	cd backend && $(PYTHON) scripts/eval_recommendations.py

## Full verification: lint + tests + benchmark
verify: lint test benchmark
	@echo "=== All checks passed ==="
