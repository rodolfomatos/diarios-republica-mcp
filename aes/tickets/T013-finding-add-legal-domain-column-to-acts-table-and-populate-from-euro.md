---
ticket: T013
title: "Add legal_domain column to acts table and populate from EuroVoc/CLERI"
phase: ticket
status: pending
type: fix
sprint: backlog
priority: low
created: '2026-12-14'
requires: []
produces: []
blocked_by: ''
closure_condition: "auto:cd /opt/ai/diarios-republica-mcp && grep -n 'legal_domain' src/diarios_republica_mcp/db/models.py"
---

# T013 — Add legal_domain column to acts table and populate from EuroVoc/CLERI

## Origin

Study finding F-07, lens(es): correctness, documentation.
- **Severity:** MINOR
- **Evidence:** src/diarios_republica_mcp/tools/search.py:97

## Closure Condition

auto:cd /opt/ai/diarios-republica-mcp && grep -n 'legal_domain' src/diarios_republica_mcp/db/models.py

## Falsifier

acts table has legal_domain column populated from EuroVoc/CLERI
