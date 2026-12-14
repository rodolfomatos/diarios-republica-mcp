---
ticket: T010
title: "Make get_act raise AMBIGUOUS for ambiguous number identifiers"
phase: ticket
status: pending
type: fix
sprint: backlog
priority: high
created: '2026-12-14'
requires: []
produces: []
blocked_by: ''
closure_condition: "auto:cd /opt/ai/diarios-republica-mcp && grep -n 'if len(acts) > 1' src/diarios_republica_mcp/tools/get_act.py"
---

# T010 — Make get_act raise AMBIGUOUS for ambiguous number identifiers

## Origin

Study finding F-04, lens(es): security, correctness.
- **Severity:** MAJOR
- **Evidence:** src/diarios_republica_mcp/tools/get_act.py:116

## Closure Condition

auto:cd /opt/ai/diarios-republica-mcp && grep -n 'if len(acts) > 1' src/diarios_republica_mcp/tools/get_act.py

## Falsifier

Ambiguous number identifiers raise AMBIGUOUS error instead of returning latest
