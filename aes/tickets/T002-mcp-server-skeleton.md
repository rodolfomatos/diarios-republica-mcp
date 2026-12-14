---
ticket: T002
title: MCP server skeleton (stdio transport, initialize, tools/list)
sprint: sprint-00
priority: high
status: in-progress
created: 2026-12-14
---

# T002 — MCP Server Skeleton

## Context
First implementation ticket. Need a working MCP server that:
1. Speaks stdio transport (primary)
2. Implements `initialize` handshake
3. Implements `tools/list` returning empty list (placeholder)
4. Can be invoked via `make run`

This is the foundation for all subsequent tools.

## Acceptance Criteria
- [ ] `make run` starts server, responds to `initialize` + `tools/list` via stdio
- [ ] MCP client (Claude Code, `mcp-cli`, or test script) can connect and list tools
- [ ] Server logs structured JSON to stderr
- [ ] Graceful shutdown on SIGTERM/SIGINT
- [ ] `make check` passes (lint, typecheck, test)

## Scope
**In scope:**
- MCP server entry point (`src/diarios_republica_mcp/server.py`)
- stdio transport implementation
- `initialize` handler (protocol version negotiation, capabilities)
- `tools/list` handler (returns empty array for now)
- Basic logging setup (structlog → JSON lines to stderr)
- Pydantic settings for config (env vars)
- Unit tests for initialize + tools/list

**Out of scope:**
- HTTP/SSE transport (T029)
- Actual tool implementations (T005, T006, etc.)
- Database integration (T003)
- PDF parsing (T004)
- Sync logic (T008+)

## Dependencies
- T001 (scaffolding) — DONE
- Python 3.11+, `mcp` package (official SDK), `pydantic-settings`, `structlog`

## Rollback
Delete `src/diarios_republica_mcp/server.py` and revert `pyproject.toml` deps if needed.

## Known Risks
- MCP SDK version compatibility (spec evolved rapidly in 2024)
- stdio transport nuances (newline-delimited JSON, no extra output)
- Windows vs Unix stdio handling (we target Linux primarily)

## Notes
- Use official MCP Python SDK: `mcp` (from `modelcontextprotocol` org)
- Follow MCP spec 2024-11-05
- Server name: `diarios-republica-mcp`
- Version: `0.1.0` (from pyproject.toml)