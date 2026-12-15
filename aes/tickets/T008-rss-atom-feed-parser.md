---
ticket: T008
title: RSS/ATOM feed parser for dre.pt new publications
sprint: sprint-01
priority: high
status: in-progress
created: 2026-12-15
---

# T008 — RSS/ATOM Feed Parser for dre.pt

## Context
Need to parse the official dre.pt RSS/ATOM feed to discover newly published legislation acts. This is the primary source for incremental sync.

## Acceptance Criteria
- [ ] Fetch and parse RSS feed from `https://dre.pt/rss/dre_legislacao_consolidada.xml`
- [ ] Parse ATOM feed as fallback
- [ ] Extract act metadata from feed entries: DRE ID, ELI URI, number, title, date, type, series
- [ ] Handle feed pagination if present
- [ ] Respect rate limiting (1 req/s)
- [ ] Idempotent: re-processing same feed entries is safe
- [ ] Tests for feed parsing with real and mock data

## Scope
**In scope:**
- `src/diarios_republica_mcp/ingestion/feed_parser.py` — RSS/ATOM parsing
- `src/diarios_republica_mcp/ingestion/__init__.py` — exports
- Tests in `tests/test_feed_parser.py`

**Out of scope:**
- HTML scrape fallback (T009)
- PDF download (T004 - done)
- Sync orchestrator (T012)

## Dependencies
- T001, T002, T003, T004 — DONE
- `feedparser` library (add to pyproject.toml)
- `httpx` with rate limiting (from T004)

## Rollback
Delete `src/diarios_republica_mcp/ingestion/feed_parser.py` and remove imports.

## Known Risks
- Feed format may change without notice
- Feed may not include all metadata (need PDF for full data)
- Feed may have pagination or be truncated

## Verification Criteria
- `make test` passes with new tests
- `make check` passes
- Can parse real dre.pt feed and extract act identifiers