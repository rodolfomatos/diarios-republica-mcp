# Common Errors — diarios-republica-mcp

## General

### Secrets Committed to Git
- **Symptom**: GitHub alerts; credentials exposed
- **Fix**: Remove from git history; rotate secrets
- **Prevention**: Pre-merge hook checks for .env, *.key, *.pem

### TODO Left in Source
- **Symptom**: `make check` fails with "Found TODO: in source"
- **Fix**: Resolve or move to docs/ROADMAP.md
- **Prevention**: pre-build hook checks for TODOs

---

## MCP Server Specific

### MCP Initialize Handshake Fails
- **Symptom**: Client connects but `initialize` returns error or times out
- **Causes**:
  - Server not implementing `on_list_tools` handler
  - Protocol version mismatch (must be `2024-11-05`)
  - ServerCapabilities missing required fields
- **Fix**: Verify `handle_initialize` returns `InitializeResult` with correct `protocol_version`, `capabilities`, `server_info`
- **Test**: `python -c "from diarios_republica_mcp.server import handle_initialize; import asyncio; print(asyncio.run(handle_initialize('test','1.0','2024-11-05',None)))"`

### Tools List Returns Wrong Type
- **Symptom**: `tools/list` returns error or non-ListToolsResult
- **Causes**:
  - Handler signature wrong (must accept `context`, `params`)
  - Return type not `ListToolsResult`
- **Fix**: Ensure `handle_list_tools(context, params) -> ListToolsResult`

### Stdio Transport Hangs
- **Symptom**: `make run` starts but client can't connect
- **Causes**:
  - Server printing to stdout (must use stderr only for logs)
  - `stdio_server()` not properly awaited
  - Missing `asyncio.run()` in main
- **Fix**: All logging to stderr (structlog configured with `PrintLoggerFactory(file=sys.stderr)`)

---

## Database & Migrations

### Alembic Migration Fails
- **Symptom**: `make db-migrate` exits with error
- **Common causes**:
  - `greenlet` not installed (`pip install greenlet`)
  - `sqlalchemy.url` not set in alembic.ini or env.py
  - Migration tries to create enum that already exists (SQLite)
  - FTS5 triggers reference wrong table/column names
- **Fix**: Run `alembic upgrade head --sql` to preview, check env.py loads settings

### FTS5 Triggers Not Firing
- **Symptom**: Full-text search returns empty results after INSERT/UPDATE/DELETE
- **Causes**:
  - Triggers not created (check migration)
  - Trigger SQL syntax error (SQLite is strict)
  - Using `content='acts'` external content table but triggers not syncing
- **Fix**: Use self-contained FTS5 (`CREATE VIRTUAL TABLE ... USING fts5(id, ...)` with UPDATE/DELETE triggers)

### Amendment Graph Has Cycles
- **Symptom**: Sync fails with "cycle detected" or queries hang
- **Causes**:
  - Mutual amendments (A alters B, B alters A)
  - Self-amendment (act amends itself)
  - Transitive cycle (A→B→C→A)
- **Fix**: Add cycle detection in sync orchestrator (`networkx.is_directed_acyclic_graph`)

### Unique Constraint Violations
- **Symptom**: `IntegrityError: UNIQUE constraint failed: acts.dre_id`
- **Causes**:
  - Re-running sync creates duplicate acts
  - Dre_id format inconsistent (leading zeros, spaces)
- **Fix**: Upsert logic in sync (`INSERT OR REPLACE` or `ON CONFLICT DO UPDATE`)

---

## Sync & Ingestion

### Rate Limit Exceeded (dre.pt)
- **Symptom**: HTTP 429 or connection refused from dre.pt
- **Causes**:
  - Sync running too fast (default: 1 req/s)
  - Multiple sync processes running
  - No retry/backoff on 429
- **Fix**: 
  - Respect `dre_rate_limit_rps` (default 1.0)
  - Use `tenacity` with exponential backoff
  - Single sync process (lock file)

### PDF Parse Fails
- **Symptom**: `pdfplumber` raises exception or extracts garbage text
- **Common causes**:
  - Scanned PDF (pre-2010) — needs OCR
  - Encrypted/protected PDF
  - Multi-column layout (pdfplumber struggles)
  - Watermarks/headers/footers polluting text
- **Fix**:
  - Try `pymupdf` (fitz) as fallback
  - Skip pages with < 50 chars extracted
  - Log failures to `sync_log` with `acts_failed` counter
  - For scanned: queue for OCR (future)

### Dre_id / Eli_uri Format Inconsistent
- **Symptom**: Same act has different identifiers across syncs
- **Causes**:
  - Dre.pt changes URL format
  - Leading zeros in dre_id (`000123456` vs `123456`)
  - Eli_uri with/without trailing slash
- **Fix**: Normalize on ingest (`dre_id.lstrip('0')`, `eli_uri.rstrip('/')`)

### Sync Not Idempotent
- **Symptom**: Running `make sync` twice creates duplicates
- **Causes**:
  - No `ON CONFLICT` handling
  - Missing `updated_at` comparison
- **Fix**: Upsert with `ON CONFLICT(dre_id) DO UPDATE SET ... WHERE updated_at < excluded.updated_at`

---

## Data Quality

### Attribution Missing from Responses
- **Symptom**: MCP tool responses don't include `source: "Diários da República (dre.pt), CC-BY 4.0"`
- **Causes**:
  - Tool implementation forgets to add source field
  - Response model doesn't include source field
- **Fix**: Add `source` field to all Pydantic response models, validate in tests

### Legal Domain Classification Wrong
- **Symptom**: Act classified as "tax" but is "labor"
- **Causes**:
  - EuroVoc descriptors missing from PDF
  - Keyword matching too broad
  - CLERI fallback not implemented
- **Fix**: 
  - Prioritize EuroVoc from PDF metadata
  - Fallback to keyword dictionary per domain
  - Log low-confidence classifications for review

### Amendment Type Misclassified
- **Symptom**: `REPUBLICA` classified as `ALTERA`
- **Causes**:
  - Regex patterns overlap ("republica" contains "publica")
  - Portuguese text variations not handled
- **Fix**: Ordered pattern matching (most specific first), test with real samples

---

## Performance

### MCP Tool Latency High
- **Symptom**: `get_act` takes > 500ms for cached data
- **Causes**:
  - No database connection pooling
  - Missing indexes on query columns
  - FTS5 not used for search
- **Fix**:
  - Enable SQLAlchemy pool (NullPool for SQLite)
  - Add composite indexes (`ix_acts_type_series_date`)
  - Use FTS5 for all text searches

### Sync Memory Spike
- **Symptom**: Sync process uses > 1GB RAM
- **Causes**:
  - Loading full PDF text into memory
  - Not streaming PDF pages
  - Accumulating acts in list before bulk insert
- **Fix**:
  - Process PDF page by page
  - Batch insert (100 acts per transaction)
  - Delete PDF file immediately after parse

### Search Slow on Large Dataset
- **Symptom**: `search_legislation` takes > 1s with 50k+ acts
- **Causes**:
  - FTS5 not using Porter stemmer
  - No trigram index for partial matches
  - Missing composite indexes
- **Fix**:
  - `tokenize='porter unicode61'` in FTS5
  - Add `sqlite3_fts5` extension for trigrams
  - `EXPLAIN QUERY PLAN` to verify index usage

---

## Testing

### Tests Flaky Due to Async
- **Symptom**: Tests pass sometimes, fail others
- **Causes**:
  - Shared database state between tests
  - `asyncio.run()` called in running event loop
  - Missing `await` on async fixtures
- **Fix**:
  - Use `db_session` fixture with `reset_database()` per test
  - Run alembic via subprocess (not `asyncio.run()`)
  - Use `pytest-asyncio` with `asyncio_mode = "auto"`

### Coverage Drops After New Code
- **Symptom**: `make check` fails with "coverage below 80%"
- **Causes**:
  - New module not imported in tests
  - Private methods not tested
  - Exception paths not covered
- **Fix**: Add tests for new module, use `--cov-append` if needed

---

## CI/CD

### GitHub Actions Timeout
- **Symptom**: CI job killed after 6 hours
- **Causes**:
  - `make sync` running in CI (downloads PDFs)
  - Alembic migration deadlock
  - Test hanging on async cleanup
- **Fix**:
  - Skip `make sync` in CI (use mock data)
  - Add `timeout-minutes: 30` to job
  - Use `--tb=short` for faster pytest output

### Dependency Audit Fails
- **Symptom**: `pip-audit` finds vulnerabilities
- **Causes**:
  - Transitive dependency outdated
  - Pinned version has CVE
- **Fix**:
  - `pip install --upgrade` vulnerable package
  - Add `pip-audit` to CI
  - Use `pip-tools` to pin dependencies

---

## Debugging Checklist

When something breaks, check in order:

1. **Logs**: `tail -f data/dre.log` (structured JSON)
2. **Database**: `sqlite3 data/dre.db ".tables"` → check row counts
3. **Migrations**: `alembic current` → should show head
4. **Sync Log**: `SELECT * FROM sync_log ORDER BY started_at DESC LIMIT 5`
5. **FTS5**: `SELECT * FROM acts_fts WHERE acts_fts MATCH 'test'`
6. **Amendment Graph**: Check for cycles with `SELECT * FROM amendments`
7. **Rate Limit**: `grep "429" logs` or check `dre_rate_limit_rps` setting
8. **PDF Failures**: `SELECT * FROM sync_log WHERE acts_failed > 0`