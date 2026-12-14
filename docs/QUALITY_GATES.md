# Quality Gates — diarios-republica-mcp

Base gates run via `make check`. Extend this file with domain-specific gates.

## Base Gates (All Projects)

| Gate | Command | Failure Action |
|------|---------|----------------|
| Docs check | `make docs-check` | BLOCKER — docs missing or stale |
| Code check | `make code-check` | BLOCKER — TODOs or structure issues |
| Test check | `make test-check` | BLOCKER — coverage below 80% |
| Lint check | `make lint-check` | BLOCKER — lint errors |
| Premise check | `make premise-check` | BLOCKER — premise propagation failure |

## MCP Server Gates

| Gate | Command | Failure Action | Details |
|------|---------|----------------|---------|
| MCP Initialize | `python -c "from diarios_republica_mcp.server import handle_initialize; import asyncio; asyncio.run(handle_initialize(None,None,'2024-11-05',None))"` | BLOCKER | Handshake must work |
| Tools List | `python -c "from diarios_republica_mcp.server import handle_list_tools; import asyncio; asyncio.run(handle_list_tools())"` | BLOCKER | Must return ListToolsResult |
| Stdio Server | `timeout 5 make run 2>&1 | head -20` | BLOCKER | Server starts without error |

## Database Gates

| Gate | Command | Failure Action | Details |
|------|---------|----------------|---------|
| Migrations | `make db-migrate` | BLOCKER | Alembic upgrade head succeeds |
| Schema Sync | `alembic check` | BLOCKER | Models match migrations |
| FTS5 Search | `python -c "from tests.test_db import *; import pytest; pytest.main(['-xvs', 'tests/test_db.py::TestFTS5'])"` | BLOCKER | FTS5 triggers work |
| Amendment DAG | `python -c "from diarios_republica_mcp.db import get_database; from diarios_republica_mcp.db.models import *; import asyncio; asyncio.run(validate_dag())"` | BLOCKER | No cycles in amendment graph |

## Sync & Ingestion Gates

| Gate | Command | Failure Action | Details |
|------|---------|----------------|---------|
| Rate Limit | `grep -r "dre_rate_limit_rps" src/ | grep -v "1.0"` | BLOCKER | Must respect 1 req/s |
| Idempotent Sync | `make sync && make sync` | BLOCKER | Re-running sync is safe |
| PDF Parse Validation | `pytest tests/test_db.py -k "create_act" -v` | BLOCKER | All parsed acts validate |

## Data Quality Gates

| Gate | Command | Failure Action | Details |
|------|---------|----------------|---------|
| Unique Constraints | `pytest tests/test_db.py -k "unique" -v` | BLOCKER | dre_id, eli_uri unique |
| Attribution | `grep -r "CC-BY" src/ | grep "source"` | BLOCKER | All responses include source |
| No PII | `grep -r "cpf\|nif\|passport" src/ || true` | BLOCKER | No personal IDs stored |

## Observability Gates

| Gate | Command | Failure Action | Details |
|------|---------|----------------|---------|
| Structured Logging | `grep -r "structlog" src/ | grep -v "__pycache__"` | BLOCKER | JSON logging configured |
| Health Check | `make doctor` | WARNING | Reports DB, DRE reachability |
| Metrics | `grep -r "prometheus\|metrics" src/ || true` | WARNING | Prometheus metrics exposed |

## Security Gates

| Gate | Command | Failure Action | Details |
|------|---------|----------------|---------|
| Dependency Audit | `pip-audit` | BLOCKER | No known vulnerabilities |
| Secret Scan | `ggshield scan path . || trufflehog filesystem .` | BLOCKER | No secrets in code |
| Secret in Config | `grep -r "password\|secret\|api_key" src/ --include="*.py" | grep -v "os.getenv" | grep -v "Field" || true` | BLOCKER | No hardcoded secrets |

## Performance Gates

| Gate | Target | Measurement |
|------|--------|-------------|
| MCP tool latency (cached) | p95 < 200ms | `make benchmark` (future) |
| Sync throughput | > 50 acts/min | Sync logs |
| Search latency (100k acts) | p95 < 500ms | FTS5 query plan |
| Memory (idle) | < 200 MB | `ps aux` |
| Memory (parsing PDF) | < 1 GB peak | `memory_profiler` |

## Gate Aliases

```bash
# Run all gates
make check

# Run specific gate categories
make check-mcp       # MCP server gates
make check-db        # Database gates
make check-sync      # Sync gates
make check-quality   # Data quality gates
make check-security  # Security gates
```

## Gate Implementation

Gates are implemented as Makefile targets and pytest tests.
See `Makefile` for `check-*` targets and `tests/` for gate tests.

## Adding New Gates

1. Add gate to appropriate table above
2. Implement as Makefile target or pytest test
3. Set failure action (BLOCKER/WARNING)
4. Run `make check` to verify