---
ticket: T015
title: "Add tests for get_act version parameter with specific dates"
phase: ticket
status: pending
type: fix
sprint: backlog
priority: low
created: '2026-12-14'
requires: []
produces: []
blocked_by: ''
closure_condition: "auto:cd /opt/ai/diarios-republica-mcp && grep -n 'version' tests/test_get_act.py"
---

# T015 — Add tests for get_act version parameter with specific dates

## Origin

Study finding F-09, lens(es): correctness, testing.
- **Severity:** MINOR
- **Evidence:** tests/test_get_act.py:150

## Closure Condition

auto:cd /opt/ai/diarios-republica-mcp && grep -n 'version' tests/test_get_act.py

## Falsifier

Tests cover version parameter with specific date and 'latest'
