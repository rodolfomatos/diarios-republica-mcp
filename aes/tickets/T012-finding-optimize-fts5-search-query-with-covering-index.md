---
ticket: T012
title: "Optimize FTS5 search query with covering index"
phase: ticket
status: pending
type: fix
sprint: backlog
priority: low
created: '2026-12-14'
requires: []
produces: []
blocked_by: ''
closure_condition: "auto:cd /opt/ai/diarios-republica-mcp && grep -n 'JOIN acts' src/diarios_republica_mcp/tools/search.py"
---

# T012 — Optimize FTS5 search query with covering index

## Origin

Study finding F-06, lens(es): performance, architecture.
- **Severity:** MINOR
- **Evidence:** src/diarios_republica_mcp/tools/search.py:130

## Closure Condition

auto:cd /opt/ai/diarios-republica-mcp && grep -n 'JOIN acts' src/diarios_republica_mcp/tools/search.py

## Falsifier

Query plan shows index-only scan on acts_fts
