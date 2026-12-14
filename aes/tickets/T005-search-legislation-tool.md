---
ticket: T005
title: Basic `search_legislation` tool (FTS5)
sprint: sprint-00
priority: high
status: in-progress
created: 2026-12-14
---

# T005 — Basic `search_legislation` Tool (FTS5)

## Context
Implement the MCP `search_legislation` tool that queries the FTS5 index for full-text search with filters.

## Acceptance Criteria
- [ ] MCP tool registered: `search_legislation`
- [ ] Input schema matches REQUIREMENTS.md FR-4.1
- [ ] FTS5 query with Portuguese stemmer (porter)
- [ ] Filters: type, series, date_from, date_to, status, legal_domain
- [ ] Pagination: page, page_size (max 100)
- [ ] Returns structured results with: dre_id, eli_uri, number, type, series, date_publication, title, summary, status, legal_domain, score
- [ ] Error handling: invalid params, empty results
- [ ] Tests for search, filters, pagination

## Scope
**In scope:**
- `src/diarios_republica_mcp/tools/search.py` — search tool implementation
- `src/diarios_republica_mcp/tools/__init__.py` — exports
- `src/diarios_republica_mcp/tools/schemas.py` — Pydantic request/response models
- Register tool in `src/diarios_republica_mcp/server.py`
- Tests in `tests/test_search.py`

**Out of scope:**
- `get_act` tool (T006)
- `get_versions` tool
- `resolve_citation` tool
- Advanced ranking (TF-IDF, BM25)

## Dependencies
- T001, T002, T003, T004 — DONE
- FTS5 index with Portuguese porter stemmer (from T003)

## Rollback
Remove tool registration and tool files.

## Known Risks
- FTS5 query syntax: need to escape special characters
- Portuguese stemming: porter stemmer for Portuguese
- Performance: large result sets with high page_size

## Verification Criteria
- `make test` passes with new tests
- `make check` passes
- Can search for "trabalho remoto" and get results
- Filters work correctly