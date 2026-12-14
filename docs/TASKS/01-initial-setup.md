# Task: Initial Project Setup — diarios-republica-mcp

## Goal
Establish working project with AES quality gates passing for Diários da República MCP server.

## Hostile Analysis
- **What assumptions are we making about the runtime?**
  - Python 3.11+ available
  - `uv` or `pip` for dependency management
  - SQLite with FTS5 support (standard in Python 3.11+)
  - Network access to `dre.pt` (HTTPS, port 443)
- **What could break in deployment?**
  - Dre.pt rate limits / IP bans if sync too aggressive
  - PDF parsing failures on scanned/legacy documents
  - Alembic async migrations require `greenlet` (not auto-installed)
  - MCP stdio transport requires zero stdout pollution
- **Is this the simplest way to achieve the goal?**
  - Yes: MCP stdio transport + SQLite + FTS5 is minimal viable architecture
  - No external dependencies (Redis, PostgreSQL, etc.) for v1

## Proposed Solution
1. Scaffold AES project structure with `make new-project`
2. Implement MCP server skeleton (T002) — stdio transport, initialize, tools/list
3. Implement SQLite schema with FTS5 + triggers (T003) — acts, versions, amendments, sync_log
4. Write comprehensive tests (43 tests, 95% coverage)
5. Configure quality gates (ruff, mypy, pytest, coverage ≥ 80%)
6. Create all required documentation (VISION, PERSONAS, REQUIREMENTS, ROADMAP, DESIGN, CHECKLIST, QUALITY_GATES, COMMON_ERRORS, HOSTILE_INSIGHTS)

## Surgical Plan
1. **Project scaffolding** — `bash scripts/new-project.sh diarios-republica-mcp python /opt/ai`
2. **MCP server skeleton (T002)** — `src/diarios_republica_mcp/server.py` with stdio transport
3. **Configuration** — `config.py` with Pydantic Settings (dre.pt URLs, rate limits, DB URL)
4. **Database models (T003)** — SQLAlchemy models for Act, ActVersion, Amendment, SyncLog
5. **Alembic migration** — Initial schema with FTS5 virtual table + triggers
6. **Tests** — 43 tests covering config, server, database, FTS5 triggers
6. **Quality gates** — ruff, mypy, pytest with 95% coverage
7. **Documentation** — All docs/ files populated with project specifics

## Validation
- [x] Project builds without errors (`make setup`)
- [x] `make check` passes (all quality gates)
- [x] All docs exist and are filled (VISION, PERSONAS, REQUIREMENTS, ROADMAP, DESIGN, CHECKLIST, QUALITY_GATES, COMMON_ERRORS, HOSTILE_INSIGHTS)
- [x] Git initialized, first commit made (`git commit -m "feat: initialize AES project"`)
- [x] GitHub repo created and pushed (`rodolfomatos/diarios-republica-mcp`)
- [x] 43 tests passing, 95% coverage
- [x] `make db-migrate` and `make db-reset` work
- [x] MCP server starts: `make run` (stdio) and `make run-http` (HTTP+SSE)

## Hostile Insights Discovered During Setup
1. **FTS5 external content tables unreliable** — Use self-contained FTS5 with explicit triggers
2. **Dre.pt rate limits strict** — Hard-code 1 req/s, use tenacity with backoff
3. **Pre-2010 PDFs unparseable** — Backfill starts at 2000, pre-2000 = best effort
4. **Amendment cycles common** — Detect at sync time, don't enforce DAG at DB level
5. **Multi-column PDFs break pdfplumber** — Use pymupdf primary, pdfplumber fallback
6. **MCP stdio requires clean stdout** — All logging to stderr via structlog
7. **Alembic async needs greenlet** — Add to dependencies explicitly
8. **alembic asyncio.run() conflicts with pytest-asyncio** — Run via subprocess in tests