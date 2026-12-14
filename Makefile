.PHONY: setup run run-http test lint format build check doctor help \
        sync sync-backfill db-migrate db-reset coverage clean

# Use venv Python if available, otherwise system Python
VENV_PYTHON := .venv/bin/python
VENV_RUFF := .venv/bin/ruff
VENV_MYPY := .venv/bin/mypy
VENV_PYTEST := .venv/bin/pytest
VENV_UVICORN := .venv/bin/uvicorn

AES_LANGUAGE ?= python
AES_LINT ?= $(VENV_RUFF) check
AES_TEST ?= $(VENV_PYTEST) --cov=src
AES_FORMAT ?= $(VENV_RUFF) format
AES_BUILD ?= $(VENV_PYTHON) -m build
AES_RUN ?= $(VENV_PYTHON) -m diarios_republica_mcp.server

export AES_LANGUAGE AES_LINT AES_TEST AES_FORMAT AES_BUILD AES_RUN

# === Development ===
setup:
	@echo "Setting up $(AES_LANGUAGE) project..."
	uv sync --all-extras 2>/dev/null || pip install -e ".[dev]"
	pre-commit install 2>/dev/null || true

run:
	@$(AES_RUN)

run-http:
	@uvicorn diarios_republica_mcp.server:main --host 0.0.0.0 --port 8080 --reload

test:
	@$(AES_TEST)

lint:
	@$(AES_LINT) src tests

format:
	@$(AES_FORMAT) src tests

build:
	@$(AES_BUILD)

# === Quality Gates ===
check: docs-check code-check test-check lint-check

docs-check:
	@test -f docs/VISION.md && grep -q "Problem" docs/VISION.md
	@test -f docs/PERSONAS.md && grep -q "Who:" docs/PERSONAS.md
	@test -f docs/REQUIREMENTS.md && grep -q "Functional" docs/REQUIREMENTS.md
	@test -f docs/ROADMAP.md && grep -q "Roadmap" docs/ROADMAP.md
	@test -f CLAUDE.md && grep -q "Intent" CLAUDE.md

code-check:
	@test -d src
	@! grep -R "TODO:" src/ tests/ 2>/dev/null || (echo "Found TODO in source code" && exit 1)

test-check:
	@$(AES_TEST) --cov-fail-under=80

lint-check:
	@$(AES_LINT) src tests
	@mypy src

# === Sync & Database ===
sync:
	@echo "Running daily sync..."
	@python -m diarios_republica_mcp.ingestion.sync

sync-backfill:
	@echo "Running historical backfill..."
	@python -m diarios_republica_mcp.ingestion.sync --backfill

db-migrate:
	@alembic upgrade head

db-reset:
	@rm -f data/dre.db
	@alembic upgrade head

# === Observability ===
coverage:
	@$(AES_TEST) --cov-report=html
	@echo "Coverage report in htmlcov/index.html"

doctor:
	@echo "=== Doctor Check ==="
	@echo "Language: $(AES_LANGUAGE)"
	@echo "Python: $$(python --version 2>&1)"
	@echo "UV: $$(uv --version 2>&1 || echo 'not installed')"
	@echo "DRE.pt reachable: $$(curl -s -o /dev/null -w '%{http_code}' https://dre.pt --max-time 5 || echo 'failed')"
	@echo "Database: $$(test -f data/dre.db && echo 'exists' || echo 'not initialized')"
	@echo "Dependencies: $$(pip list --outdated --format=freeze 2>/dev/null | wc -l) outdated"

# === Maintenance ===
clean:
	@rm -rf .pytest_cache .mypy_cache .ruff_cache htmlcov dist build *.egg-info
	@find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

help:
	@echo "=== diarios-republica-mcp Commands ==="
	@echo "Development:"
	@echo "  make setup         - Install dependencies & pre-commit hooks"
	@echo "  make run           - Run MCP server (stdio transport)"
	@echo "  make run-http      - Run MCP server (HTTP+SSE on :8080)"
	@echo "  make test          - Run tests with coverage"
	@echo "  make lint          - Run ruff + mypy"
	@echo "  make format        - Format code with ruff"
	@echo "  make check         - Run all quality gates (CI)"
	@echo ""
	@echo "Sync & Database:"
	@echo "  make sync          - Run daily sync once"
	@echo "  make sync-backfill - Historical backfill (2000-present)"
	@echo "  make db-migrate    - Run alembic migrations"
	@echo "  make db-reset      - Drop & recreate database"
	@echo ""
	@echo "Observability:"
	@echo "  make coverage      - HTML coverage report"
	@echo "  make doctor        - Full health check"
	@echo ""
	@echo "Maintenance:"
	@echo "  make clean         - Clean build artifacts"