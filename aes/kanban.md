---
project: diarios-republica-mcp
created: 2026-12-14
current_sprint: sprint-01
current_ticket: T009
---

# Kanban — diarios-republica-mcp

## Backlog
| ID | Title | Sprint | Priority | Status |
|----|-------|--------|----------|--------|
| T001 | Project scaffolding & AES init | sprint-00 | HIGH | DONE |
| T002 | MCP server skeleton (stdio transport, initialize, tools/list) | sprint-00 | HIGH | DONE |
| T003 | SQLite schema + migrations (acts, versions, amendments, FTS5) | sprint-00 | HIGH | DONE |
| T004 | PDF download + text extraction (pdfplumber/pymupdf) | sprint-00 | HIGH | DONE |
| T005 | Basic `search_legislation` tool (FTS5) | sprint-00 | HIGH | DONE |
| T006 | Basic `get_act` tool | sprint-00 | HIGH | DONE |
| T007 | Make check passes (lint, test, typecheck) | sprint-00 | HIGH | DONE |
| T008 | RSS/ATOM feed parser | sprint-01 | HIGH | DONE |
| T009 | HTML scrape fallback | sprint-01 | HIGH | IN_PROGRESS |
| T010 | PDF metadata extraction | sprint-01 | HIGH | PENDING |
| T011 | Act type classification | sprint-01 | HIGH | PENDING |
| T012 | Incremental sync orchestrator | sprint-01 | HIGH | PENDING |
| T013 | Amendment/rectification detection | sprint-01 | HIGH | PENDING |
| T014 | Amendment graph builder | sprint-01 | HIGH | PENDING |

## Sprint 00 — Foundation (Week 1)
**Goal:** MCP server skeleton + local DB + one working tool

| ID | Title | Status |
|----|-------|--------|
| T001 | Project scaffolding & AES init | DONE |
| T002 | MCP server skeleton | DONE |
| T003 | SQLite schema + migrations | DONE |
| T004 | PDF download + text extraction | DONE |
| T005 | Basic search_legislation tool | DONE |
| T006 | Basic get_act tool | DONE |
| T007 | Make check passes | DONE |

## Sprint 01 — Core Ingestion (Week 2)
**Goal:** Automated daily sync from dre.pt working end-to-end

| ID | Title | Status |
|----|-------|--------|
| T008 | RSS/ATOM feed parser | DONE |
| T009 | HTML scrape fallback | IN_PROGRESS |
| T010 | PDF metadata extraction | BACKLOG |
| T011 | Act type classification | BACKLOG |
| T012 | Incremental sync orchestrator | BACKLOG |
| T013 | Amendment/rectification detection | BACKLOG |
| T014 | Amendment graph builder | BACKLOG |

## Done
| ID | Title | Completed |
|----|-------|-----------|
| T001 | Project scaffolding & AES init | 2026-12-14 |
| T002 | MCP server skeleton (stdio transport, initialize, tools/list) | 2026-12-14 |
| T003 | SQLite schema + migrations (acts, versions, amendments, FTS5) | 2026-12-14 |
| T004 | PDF download + text extraction (pdfplumber/pymupdf) | 2026-12-14 |
| T005 | Basic search_legislation tool (FTS5) | 2026-12-14 |
| T006 | Basic get_act tool | 2026-12-14 |
| T007 | Make check passes (lint, test, typecheck) | 2026-12-14 |
| T008 | RSS/ATOM feed parser | 2026-12-15 |