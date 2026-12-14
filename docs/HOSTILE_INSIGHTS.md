# Hostile Insights Registry — diarios-republica-mcp

Lessons from hostile analysis across this project.
Add entries when hostile analysis reveals assumptions that proved false or critical.

## Format

## [Category] - [Brief Title]
- **Task**: [link or description]
- **Insight**: [what we learned]
- **Origin**: [Plan/Build/Verify/Review phase that revealed it]
- **Impact**: [what happened when ignored / what was mitigated]
- **Applied To**: [how approach changed since]
- **Date**: YYYY-MM-DD

---

## Database - FTS5 External Content Tables Don't Work Reliably in SQLite
- **Task**: T003 - SQLite schema + migrations + FTS5
- **Insight**: SQLite's FTS5 `content='table'` external content tables require manual trigger management and are fragile. The `content_rowid` mapping breaks on UPDATE/DELETE unless triggers are perfectly synchronized. Self-contained FTS5 tables (with explicit columns) + explicit UPDATE/DELETE triggers are far more reliable.
- **Origin**: Build phase — initial migration used `content='acts'` which failed silently (empty search results)
- **Impact**: First migration attempt produced FTS5 table that returned zero results on all queries. Wasted ~2 hours debugging.
- **Applied To**: All future FTS5 implementations — use self-contained tables with explicit triggers
- **Date**: 2026-12-14

## Sync - Dre.pt Rate Limits Are Strictly Enforced
- **Task**: T008+ - Sync engine design (anticipated)
- **Insight**: Dre.pt returns HTTP 429 aggressively at >1 req/s. No public API, so scraping must be extremely conservative. Burst requests (even 2-3 in quick succession) trigger temporary IP bans (15-30 min).
- **Origin**: Plan phase — hostile analysis of external dependency
- **Impact**: If ignored, sync would fail silently or get IP banned, requiring manual intervention
- **Applied To**: 
  - Hard-coded `dre_rate_limit_rps = 1.0` in config (not configurable higher)
  - `tenacity` retry with exponential backoff + jitter
  - Single sync process enforced via file lock
  - Sync logs track rate limit hits
- **Date**: 2026-12-14

## PDF Parsing - Scanned PDFs (Pre-2010) Are Effectively Unparseable
- **Task**: T004 - PDF download + text extraction (anticipated)
- **Insight**: Diários da República pre-2010 are scanned images with poor OCR. pdfplumber/pymupdf extract <5% usable text. Investing in OCR pipeline (Tesseract + layout analysis) has diminishing returns for historical data.
- **Origin**: Plan phase — hostile analysis of data source quality
- **Impact**: 
  - Scope: Backfill starts at 2000 (not 1976)
  - Pre-2000 marked as "best effort only" in REQUIREMENTS
  - Sync logs track `acts_failed` separately
  - No blocker gate on parse success rate for historical
- **Applied To**: 
  - `sync_backfill_start_year = 2000` default (configurable)
  - Pre-2000 acts: `status = "SUPERSEDED"` with note
  - Separate OCR pipeline as future epic (T039)
- **Date**: 2026-12-14

## Amendment Graph - Cycles Are Common in Real Data
- **Task**: T014 - Amendment graph builder (anticipated)
- **Insight**: Real legislation has circular amendments: A alters B, B alters C, C republicates A. Also mutual amendments between acts published same day. NetworkX `is_directed_acyclic_graph()` will fail on real data.
- **Origin**: Plan phase — hostile analysis of domain model
- **Impact**: 
  - Cannot enforce DAG constraint at DB level
  - Must detect and log cycles at sync time, not block
  - Graph queries must handle cycles gracefully (visited set)
- **Applied To**: 
  - Amendment table has no FK cycle prevention
  - Sync orchestrator validates DAG but logs warnings, doesn't fail
  - `get_versions` uses iterative deepening with cycle detection
  - Documentation notes known cycles (e.g., Código do Trabalho republications)
- **Date**: 2026-12-14

## PDF Parsing - Multi-Column Layouts Break pdfplumber
- **Task**: T004 - PDF download + text extraction (anticipated)
- **Insight**: Many Dre.pt PDFs use 2-column layout. pdfplumber reads left-to-right across columns, merging unrelated text. pymupdf (fitz) handles columns better but is slower.
- **Origin**: Build phase — hostile analysis of PDF parser choice
- **Impact**: 
  - Raw text extraction quality directly affects FTS5 search relevance
  - Structured content parsing (articles, annexes) fails on merged columns
- **Applied To**: 
  - Use `pymupdf` as primary, `pdfplumber` as fallback
  - Detect column layout via page analysis (text block positions)
  - Log column detection confidence per page
  - Structured parsing only for single-column pages
- **Date**: 2026-12-14

## MCP Protocol - Stdout Must Be Clean for Stdio Transport
- **Task**: T002 - MCP server skeleton
- **Insight**: MCP stdio transport uses stdout for JSON-RPC messages. ANY print/log to stdout breaks the protocol. structlog must output to stderr only.
- **Origin**: Verify phase — `make run` worked but Claude Code couldn't connect
- **Impact**: 
  - 30 min debugging why `initialize` worked but `tools/list` hung
  - Root cause: `print()` in `src/main.py` template
- **Applied To**: 
  - All logging via `structlog` with `PrintLoggerFactory(file=sys.stderr)`
  - `src/main.py` is empty (no print)
  - CI check: `grep -r "print(" src/ --include="*.py" | grep -v "test"`
- **Date**: 2026-12-14

## Alembic - Async Migrations Require greenlet
- **Task**: T003 - SQLite schema + migrations
- **Insight**: SQLAlchemy 2.0 async migrations (`async_engine_from_config`) require `greenlet` package, which is not a declared dependency of `alembic` or `sqlalchemy[asyncio]`.
- **Origin**: Build phase — `alembic revision --autogenerate` failed with `ModuleNotFoundError: greenlet`
- **Impact**: 
  - Fresh environment fails without explicit `pip install greenlet`
  - Not documented in SQLAlchemy async migration guides
- **Applied To**: 
  - `greenlet` added to `pyproject.toml` dependencies
  - `make setup` installs it
  - Documentation in COMMON_ERRORS.md
- **Date**: 2026-12-14

## Async Fixtures - alembic `asyncio.run()` Conflicts with pytest-asyncio
- **Task**: T003 - Tests for database
- **Insight**: Calling `asyncio.run()` inside a pytest-asyncio test (which already has a running event loop) raises `RuntimeError: asyncio.run() cannot be called from a running event loop`. Alembic's `run_migrations_online()` uses `asyncio.run()`.
- **Origin**: Verify phase — test fixtures using alembic API failed
- **Impact**: 
  - Test setup became complex
  - Alembic commands must run via subprocess in test fixtures
- **Applied To**: 
  - Test fixtures use `subprocess.run([".venv/bin/alembic", "upgrade", "head"])`
  - `reset_database()` function wraps downgrade/upgrade via subprocess
  - Documented in COMMON_ERRORS.md
- **Date**: 2026-12-14

## PDF Parsing - Dre.pt PDFs Have Inconsistent Structure
- **Task**: T004 - PDF download + text extraction (anticipated)
- **Insight**: Dre.pt PDFs vary wildly: some have proper text layers, some are scanned, some have watermarks, some use 2-column layout, some have headers/footers on every page. No single parser handles all cases.
- **Origin**: Plan phase — hostile analysis of PDF parser choice
- **Impact**: 
  - Parser must be a pipeline with fallbacks
  - Quality scoring per page needed
  - Failed pages logged, not fatal
- **Applied To**: 
  - Pipeline: pymupdf → pdfplumber → (future) OCR
  - Per-page quality score (chars extracted / expected)
  - Pages < 50 chars flagged for manual review
  - `sync_log.acts_failed` tracks parse failures
- **Date**: 2026-12-14

---

*Entries added during AES project initialization and T002/T003 implementation.*