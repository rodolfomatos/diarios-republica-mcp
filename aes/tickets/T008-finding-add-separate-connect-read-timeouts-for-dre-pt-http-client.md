---
ticket: T008
title: "Add separate connect/read timeouts for dre.pt HTTP client"
phase: ticket
status: pending
type: fix
sprint: backlog
priority: high
created: '2026-12-14'
requires: []
produces: []
blocked_by: ''
closure_condition: "auto:cd /opt/ai/diarios-republica-mcp && grep -n 'timeout' src/diarios_republica_mcp/ingestion/pdf_downloader.py"
---

# T008 — Add separate connect/read timeouts for dre.pt HTTP client

## Origin

Study finding F-02, lens(es): security, performance.
- **Severity:** MAJOR
- **Evidence:** src/diarios_republica_mcp/ingestion/pdf_downloader.py:31

## Closure Condition

auto:cd /opt/ai/diarios-republica-mcp && grep -n 'timeout' src/diarios_republica_mcp/ingestion/pdf_downloader.py

## Falsifier

HTTP client has separate connect and read timeouts configured
