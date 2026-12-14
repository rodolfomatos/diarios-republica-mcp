---
ticket: T007
title: "Improve PDF parser robustness for multi-column and scanned DRE PDFs"
phase: ticket
status: pending
type: fix
sprint: backlog
priority: high
created: '2026-12-14'
requires: []
produces: []
blocked_by: ''
closure_condition: "auto:cd /opt/ai/diarios-republica-mcp && python3 -c \"import fitz; import pdfplumber; print('OK')\""
---

# T007 — Improve PDF parser robustness for multi-column and scanned DRE PDFs

## Origin

Study finding F-01, lens(es): security, correctness.
- **Severity:** MAJOR
- **Evidence:** src/diarios_republica_mcp/ingestion/pdf_parser.py:86

## Closure Condition

auto:cd /opt/ai/diarios-republica-mcp && python3 -c "import fitz; import pdfplumber; print('OK')"

## Falsifier

Both parsers handle multi-column and scanned PDFs correctly with >95% accuracy on sample DRE PDFs
