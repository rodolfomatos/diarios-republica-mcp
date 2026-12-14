---
ticket: T006
title: Basic `get_act` tool
sprint: sprint-00
priority: high
status: in-progress
created: 2026-12-14
---

# T006 — Basic `get_act` Tool

## Context
Implement the MCP `get_act` tool that retrieves a full act by identifier (DRE ID, ELI URI, or number like "12/2024").

## Acceptance Criteria
- [ ] MCP tool registered: `get_act`
- [ ] Input schema matches REQUIREMENTS.md FR-1.4
- [ ] Accepts identifier: DRE ID, ELI URI, or number (e.g., "12/2024")
- [ ] Optional version parameter: specific date (YYYY-MM-DD) or "latest"
- [ ] Returns full act with all metadata + raw_text + structured_content
- [ ] Error handling: NOT_FOUND, AMBIGUOUS, PARSE_FAILED
- [ ] Tests for get_act with various identifier types

## Scope
**In scope:**
- `src/diarios_republica_mcp/tools/get_act.py` — get_act tool implementation
- Register tool in `src/diarios_republica_mcp/server.py`
- Tests in `tests/test_get_act.py`

**Out of scope:**
- `get_versions` tool
- `resolve_citation` tool
- Version timeline (T019)

## Dependencies
- T001, T002, T003, T004, T005 — DONE
- Database models (Act) from T003

## Rollback
Remove tool registration and tool file.

## Known Risks
- Identifier resolution: DRE ID vs ELI URI vs number format
- Version selection: latest vs specific date
- Not found vs ambiguous identifier

## Verification Criteria
- `make test` passes with new tests
- `make check` passes
- Can retrieve act by number "12/2024"
- Can retrieve act by DRE ID
- Can retrieve act by ELI URI
- Version parameter works