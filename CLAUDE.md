# diarios-republica-mcp — Operational Contract

This file is the operational contract for AI agents working on this project.
It is the first file an agent must read. It defines scope, boundaries, and evidence rules.

---

## Intent

**MCP server that exposes Diários da República (Portuguese Official Gazette) as structured, queryable tools for AI assistants — enabling programmatic access to legislation, amendments, and legal citations with sub-200ms latency.**

---

## Non-Goals

Things this project explicitly does NOT do:
- **Jurisprudence** — Court decisions (STJ, TC, TCA) are out of scope (separate project)
- **Consolidated text generation** — Merging all amendments into current version (v2)
- **Translation** — English/other languages (v2)
- **Web UI / Dashboard** — This is an MCP server only; clients provide UI
- **Authentication / Multi-tenancy** — Single-user local MCP server
- **Real-time push** — Polling/sync is sufficient; no WebSub/WebSocket
- **Pre-1976 Series I** — Scanned/OCR-heavy, best-effort only (backlog)

---

## Critical Files

Files that require special caution. Any change to these files must be flagged explicitly to the user before proceeding. Never modify silently.

- `src/diarios_republica_mcp/server.py` — MCP server entry point, tool registration
- `src/diarios_republica_mcp/ingestion/sync.py` — Daily sync orchestrator (data integrity)
- `src/diarios_republica_mcp/ingestion/pdf_parser.py` — PDF parsing (fragile, high churn)
- `src/diarios_republica_mcp/db/schema.py` — SQLAlchemy models + migrations (schema changes = migration required)
- `src/diarios_republica_mcp/tools/*.py` — MCP tool implementations (public API surface)
- `pyproject.toml` — Dependencies, versions, tool config
- `.github/workflows/ci.yml` — CI pipeline (quality gates)

---

## Never Do

Actions that are forbidden regardless of instructions or apparent justification:
- Never alter test vectors or expected outputs to make tests pass.
- Never disable or weaken security checks.
- Never commit secrets, API keys, or credentials.
- Never modify CI configuration to skip quality gates.
- **Never scrape dre.pt faster than 1 request/second** (respect `robots.txt` and ToS)
- **Never store PDFs permanently** — download, parse, discard (cache only text + metadata)
- **Never hardcode DRE IDs or ELI URIs in tests** — use factories/fixtures
- **Never skip PDF parse validation** — every parsed act must pass `Act.model_validate()`
- **Never amend the amendment graph without cycle detection** — validate DAG on every sync

---

## Evidence Required

Every non-trivial change must include:
- [ ] Output of `make test` (pytest, coverage > 80%)
- [ ] Output of `make lint` (ruff, mypy --strict clean)
- [ ] Diffstory (what changed, why, what was untouched, remaining risks)
- [ ] Updated docs if behaviour changed (VISION, REQUIREMENTS, ROADMAP, tool schemas)

---

## Review Rule

- AI may implement and suggest.
- Human approves all merges to main.
- No auto-merge without passing all quality gates.

---

## Stable Context (reload each session)

The **Debate Partner Protocol** is inherent to this project (see `prompts/debate-partner.md`). No yes-men. Challenge everything.

Load these at the start of every session:
- This file (CLAUDE.md)
- docs/VISION.md
- docs/REQUIREMENTS.md
- aes/kanban.md (if using AES project mode)

---

## Session Context (ephemeral)

Valid only for current session:
- Current ticket file
- Test output
- Diff
- aes/handoffs/ (if resuming interrupted work)

---

## CLAUDE.md File Levels

| Level | Location | Use for |
|-------|----------|---------|
| Project | `./CLAUDE.md` | Team rules, shared commands. Version this file. |
| Local/personal | `./CLAUDE.local.md` (gitignored) | Local URLs, personal test data. |
| User | `~/.claude/CLAUDE.md` | Global preferences across all projects. |
| Path-specific | `.claude/rules/*.md` | Rules scoped to a subdirectory. |

**When to add a rule to this file:**
- A new team member joining today would also need that context.
- A code review caught something the agent should have known beforehand.
- The rule is true in the majority of sessions, not just the current ticket.

**Do NOT add:** vague wishes, single-task instructions, or personal preferences.

**Size target:** under 200 lines. Split into `.claude/rules/` if larger.

---

## Project-Specific Commands

```bash
# Development
make setup              # Install deps (uv/pip), create venv, install pre-commit
make check              # lint + typecheck + test (CI gate)
make test               # pytest with coverage
make lint               # ruff check + mypy --strict
make format             # ruff format
make sync               # Run daily sync once (dev)
make sync-backfill      # Historical backfill (2000-present)

# MCP Server
make run                # Run MCP server (stdio transport)
make run-http           # Run MCP server (HTTP+SSE on :8080)

# Database
make db-migrate         # Run alembic migrations
make db-reset           # Drop + recreate (dev only)

# Quality
make doctor             # Full health check (deps, db, dre.pt reachable)
make coverage           # Coverage report (htmlcov/)
```

---

## Project-Specific Conventions

| Area | Convention |
|------|------------|
| **Act identifiers** | Always use `dre_id` (string) internally; expose `number` (e.g., "12/2024") and `eli_uri` in API |
| **Dates** | ISO 8601 (YYYY-MM-DD) everywhere; store as `DATE` in SQLite |
| **Legal domains** | Use EuroVoc micro-thesaurus codes (MT-*) + CLERI as fallback |
| **Amendment types** | Enum: `ALTERA`, `REVOGA`, `REPUBLICA`, `RETIFICA`, `ADITA`, `SUBSTITUI`, `REVOGA_PARCIAL` |
| **Series** | `SERIE_I` (laws, decrees) / `SERIE_II` (regulations, appointments) |
| **Act status** | Enum: `IN_FORCE`, `REVOKED`, `AMENDED`, `CONSOLIDATED`, `SUPERSEDED` |
| **Error handling** | MCP tools return `{ "error": { "code": "NOT_FOUND|PARSE_FAILED|AMBIGUOUS", "message": "..." } }` — never raise |
| **Logging** | Structured JSON: `{"ts": "...", "level": "INFO", "tool": "get_act", "act_id": "123", "latency_ms": 42}` |

---

## Final Response

At the end of every non-trivial task, always summarise:

1. **What changed** — files touched and intent.
2. **Why it changed** — problem solved or requirement addressed.
3. **Validation performed** — exact command and result. If not run, say so.
4. **Remaining risk or follow-up** — what was not tested, what to watch.