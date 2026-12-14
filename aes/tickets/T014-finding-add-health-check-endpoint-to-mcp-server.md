---
ticket: T014
title: "Add health check endpoint to MCP server"
phase: ticket
status: pending
type: fix
sprint: backlog
priority: high
created: '2026-12-14'
requires: []
produces: []
blocked_by: ''
closure_condition: "auto:cd /opt/ai/diarios-republica-mcp && grep -n 'health' src/diarios_republica_mcp/server.py"
---

# T014 — Add health check endpoint to MCP server

## Origin

Study finding F-08, lens(es): security, operations.
- **Severity:** MAJOR
- **Evidence:** src/diarios_republica_mcp/server.py:140

## Closure Condition

auto:cd /opt/ai/diarios-republica-mcp && grep -n 'health' src/diarios_republica_mcp/server.py

## Falsifier

MCP server has /health endpoint returning server status
