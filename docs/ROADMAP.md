# Roadmap

## Sprint 0 — Foundation (Week 1)
**Goal:** MCP server skeleton + local DB + one working tool

| Ticket | Title | Effort | Priority | Status |
|--------|-------|--------|----------|--------|
| T001 | Project scaffolding & AES init | 1 | HIGH | DONE |
| T002 | MCP server skeleton (stdio transport, initialize, tools/list) | 2 | HIGH | PENDING |
| T003 | SQLite schema + migrations (acts, versions, amendments, FTS5) | 3 | HIGH | PENDING |
| T004 | PDF download + text extraction (pdfplumber/pymupdf) | 3 | HIGH | PENDING |
| T005 | Basic `search_legislation` tool (FTS5) | 2 | HIGH | PENDING |
| T006 | Basic `get_act` tool | 1 | HIGH | PENDING |
| T007 | Make check passes (lint, test, typecheck) | 1 | HIGH | PENDING |

---

## Sprint 1 — Core Ingestion (Week 2)
**Goal:** Automated daily sync from dre.pt working end-to-end

| Ticket | Title | Effort | Priority | Status |
|--------|-------|--------|----------|--------|
| T008 | RSS/ATOM feed parser for new publications | 2 | HIGH | BACKLOG |
| T009 | HTML scrape fallback for series listing | 2 | HIGH | BACKLOG |
| T010 | PDF metadata extraction (DRE number, ELI, dates, signatories) | 3 | HIGH | BACKLOG |
| T011 | Act type classification (Decreto-Lei, Lei, Portaria, etc.) | 2 | HIGH | BACKLOG |
| T012 | Incremental sync orchestrator (idempotent, resumable) | 3 | HIGH | BACKLOG |
| T013 | Amendment/rectification/republication detection | 3 | HIGH | BACKLOG |
| T014 | Amendment graph builder + cycle detection | 2 | MEDIUM | BACKLOG |

---

## Sprint 2 — Search & Citations (Week 3)
**Goal:** Rich query capabilities + citation resolution

| Ticket | Title | Effort | Priority | Status |
|--------|-------|--------|----------|--------|
| T015 | Full-text search with Portuguese stemmer (FTS5 + porter) | 2 | HIGH | BACKLOG |
| T016 | Filter by type, series, date, status, legal_domain | 2 | HIGH | BACKLOG |
| T017 | EuroVoc/CLERI integration for legal_domain tagging | 3 | MEDIUM | BACKLOG |
| T018 | `resolve_citation` tool (regex + fuzzy match) | 3 | HIGH | BACKLOG |
| T019 | `get_versions` tool (timeline with changelog) | 2 | HIGH | BACKLOG |
| T020 | `get_daily_changes` tool (change feed) | 1 | MEDIUM | BACKLOG |

---

## Sprint 3 — Quality & Hardening (Week 4)
**Goal:** Production-ready: observability, error handling, tests

| Ticket | Title | Effort | Priority | Status |
|--------|-------|--------|----------|--------|
| T021 | Structured logging + Prometheus metrics | 2 | HIGH | BACKLOG |
| T022 | Health check endpoint | 1 | MEDIUM | BACKLOG |
| T023 | Rate limiting & retry logic for dre.pt | 2 | HIGH | BACKLOG |
| T024 | Parse failure handling + dead letter queue | 2 | HIGH | BACKLOG |
| T025 | Integration tests (mock dre.pt responses) | 3 | HIGH | BACKLOG |
| T026 | Historical backfill script (2000-present) | 5 | MEDIUM | BACKLOG |
| T027 | Documentation: README, MCP client config examples | 2 | MEDIUM | BACKLOG |

---

## Sprint 4 — Advanced Features (Week 5-6)
**Goal:** Differentiators & developer experience

| Ticket | Title | Effort | Priority | Status |
|--------|-------|--------|----------|--------|
| T028 | `export_corpus` tool (JSONL/Parquet streaming) | 3 | MEDIUM | BACKLOG |
| T029 | HTTP+SSE transport (optional, for remote clients) | 3 | LOW | BACKLOG |
| T030 | "What changed" query (amendments in period) | 2 | MEDIUM | BACKLOG |
| T031 | Similar acts recommendation (EuroVoc overlap) | 2 | LOW | BACKLOG |
| T032 | Consolidated text generation (merge amendments) | 5 | LOW | BACKLOG |
| T033 | Docker image + docker-compose for easy deploy | 2 | MEDIUM | BACKLOG |

---

## Backlog (Unprioritized)
| Ticket | Title | Effort | Priority |
|--------|-------|--------|----------|
| T034 | Jurisprudence integration (STJ/DGSI API) | 8 | LOW |
| T035 | English translation layer | 5 | LOW |
| T036 | Web UI for browsing/searching | 8 | LOW |
| T037 | Multi-tenancy / API keys | 5 | LOW |
| T038 | Real-time push (WebSub/WebSocket) | 3 | LOW |
| T039 | Pre-1976 Series I (scanned, OCR-heavy) | 13 | LOW |

---

## Effort Scale
- 1 = < 4 hours (trivial)
- 2 = 4-8 hours (small)
- 3 = 1-2 days (medium)
- 5 = 3-5 days (large)
- 8 = 1-2 weeks (epic)
- 13 = 3+ weeks (major)

## Priority Definitions
- **HIGH**: Blocks next sprint or core value prop
- **MEDIUM**: Important but not blocking
- **LOW**: Nice to have, deferrable