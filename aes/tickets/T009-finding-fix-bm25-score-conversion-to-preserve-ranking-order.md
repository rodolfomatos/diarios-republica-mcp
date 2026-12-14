---
ticket: T009
title: "Fix BM25 score conversion to preserve ranking order"
phase: ticket
status: pending
type: fix
sprint: backlog
priority: low
created: '2026-12-14'
requires: []
produces: []
blocked_by: ''
closure_condition: "auto:cd /opt/ai/diarios-republica-mcp && grep -n '1.0 / (1.0 + abs' src/diarios_republica_mcp/tools/search.py"
---

# T009 — Fix BM25 score conversion to preserve ranking order

## Origin

Study finding F-03, lens(es): correctness, architecture.
- **Severity:** MINOR
- **Evidence:** src/diarios_republica_mcp/tools/search.py:165

## Closure Condition

auto:cd /opt/ai/diarios-republica-mcp && grep -n '1.0 / (1.0 + abs' src/diarios_republica_mcp/tools/search.py

## Falsifier

BM25 ranking produces higher scores for better matches
