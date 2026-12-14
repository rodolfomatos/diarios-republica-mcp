---
ticket: T004
title: PDF download + text extraction (pdfplumber/pymupdf)
sprint: sprint-00
priority: high
status: in-progress
created: 2026-12-14
---

# T004 — PDF Download + Text Extraction

## Context
Need to download PDFs from dre.pt and extract structured text for full-text search and metadata extraction.

## Acceptance Criteria
- [ ] HTTP client with rate limiting (1 req/s) and retry logic
- [ ] PDF download with streaming (don't load full PDF in memory)
- [ ] Text extraction using pymupdf (primary) + pdfplumber (fallback)
- [ ] Per-page quality scoring (chars extracted / expected)
- [ ] Multi-column detection via text block positions
- [ ] Metadata extraction (DRE number, ELI URI, dates, title, pages)
- [ ] Act type classification from content/layout
- [ ] Sync log integration (acts_processed, acts_created, acts_failed)
- [ ] Tests for extraction quality and error handling

## Scope
**In scope:**
- `src/diarios_republica_mcp/ingestion/pdf_downloader.py` — HTTP download with rate limiting
- `src/diarios_republica_mcp/ingestion/pdf_parser.py` — Text extraction + metadata
- `src/diarios_republica_mcp/ingestion/__init__.py` — Exports
- Tests in `tests/test_pdf.py`

**Out of scope:**
- RSS/ATOM feed parsing (T008)
- HTML scrape fallback (T009)
- Sync orchestrator (T012)
- Amendment detection (T013)

## Dependencies
- T001, T002, T003 — DONE
- pymupdf (fitz), pdfplumber (already in pyproject.toml)
- httpx with tenacity for retries

## Rollback
Delete `src/diarios_republica_mcp/ingestion/` and revert imports if needed.

## Known Risks
- pymupdf may not be installed on all systems (C extension)
- Multi-column PDFs: pymupdf handles better than pdfplumber
- Scanned PDFs (pre-2010): OCR needed, not in scope
- Watermarks/headers/footers pollute text extraction
- PDF size: some acts have 100+ pages

## Verification Criteria
- `make test` passes with new tests
- `make lint` passes
- `make check` passes (all gates)
- Can download and parse a real DRE PDF