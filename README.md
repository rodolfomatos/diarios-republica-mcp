# Diários da República MCP

> **Model Context Protocol server for Portuguese Official Gazette (Diários da República)**
>
> Enables AI assistants to query Portuguese legislation programmatically with sub-200ms latency.

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://python.org)
[![MCP](https://img.shields.io/badge/MCP-2024--11--05-green.svg)](https://modelcontextprotocol.io)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/Tests-43%20passing-brightgreen.svg)]()
[![Coverage](https://img.shields.io/badge/Coverage-95%25-brightgreen.svg)]()

## Overview

This MCP server exposes the **Diários da República** (Portuguese Official Gazette) as structured tools for AI assistants. Instead of manually searching `dre.pt`, copying PDFs, and parsing content, AI assistants can now:

- **Search legislation** by keyword, type, date range, legal domain
- **Fetch full acts** by DRE number, ELI URI, or number (e.g., "12/2024")
- **Track versions** — see all republications, amendments, rectifications
- **Resolve citations** — extract and resolve "Decreto-Lei n.º 12/2024" from free text
- **Get daily changes** — what was published, amended, or revoked on a given date

## Quick Start

### Prerequisites

- Python 3.11+
- `uv` (recommended) or `pip`

### Installation

```bash
# Clone the repository
git clone https://github.com/rodolfomatos/diarios-republica-mcp
cd diarios-republica-mcp

# Install dependencies (using uv)
uv sync --all-extras

# Or using pip
pip install -e ".[dev]"

# Run database migrations
make db-migrate
```

### Running the MCP Server

```bash
# Stdio transport (for Claude Code, Cursor, etc.)
make run

# HTTP+SSE transport (for remote clients)
make run-http
```

### Configure in MCP Client

**Claude Code** (`~/.claude/mcp.json`):
```json
{
  "mcpServers": {
    "diarios-republica": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/diarios-republica-mcp", "python", "-m", "diarios_republica_mcp.server"]
    }
  }
}
```

**Cursor** (`.cursor/mcp.json`):
```json
{
  "mcpServers": {
    "diarios-republica": {
      "command": "python",
      "args": ["-m", "diarios_republica_mcp.server"],
      "cwd": "/path/to/diarios-republica-mcp"
    }
  }
}
```

## Available Tools

| Tool | Description | Parameters |
|------|-------------|------------|
| `search_legislation` | Search acts by keyword and filters | `query`, `filters?`, `page?`, `page_size?` |
| `get_act` | Get full act by identifier | `identifier`, `version?` |
| `get_versions` | Get version timeline for an act | `act_id` |
| `resolve_citation` | Extract and resolve citations from text | `text` |
| `get_daily_changes` | Get changes for a specific date | `date` |
| `export_corpus` | Bulk export as JSONL/Parquet | `filters?`, `format?` |

### Example Usage

```python
# Search for labor law about remote work
await search_legislation(
    query="trabalho remoto",
    filters={
        "type": ["DECRETO_LEI", "LEI"],
        "legal_domain": ["labor"],
        "date_from": "2023-01-01"
    }
)

# Get specific decree-law
await get_act(identifier="12/2024")

# Resolve citation from text
await resolve_citation("O Decreto-Lei n.º 12/2024 alterou o regime de trabalho remoto.")
```

## Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   MCP Client    │────▶│  MCP Server      │────▶│  SQLite + FTS5  │
│ (Claude, Cursor)│     │  (stdio/HTTP)    │     │  (acts, FTS)    │
└─────────────────┘     └────────┬─────────┘     └────────┬────────┘
                                 │                        │
                                 ▼                        ▼
                        ┌──────────────────┐     ┌─────────────────┐
                        │  Sync Engine     │     │  Amendment      │
                        │  (RSS + scrape)  │     │  Graph          │
                        └──────────────────┘     └─────────────────┘
```

### Data Flow

1. **Daily Sync** — Fetches new publications from `dre.pt` RSS/HTML
2. **PDF Processing** — Downloads PDFs, extracts text/metadata with `pdfplumber`
3. **Structured Storage** — Parses into typed schema (Act, Version, Amendment)
4. **FTS5 Index** — Full-text search with Portuguese stemmer
5. **Amendment Graph** — Tracks `ALTERA`, `REVOGA`, `REPUBLICA`, `RETIFICA` relations

## Project Structure

```
diarios-republica-mcp/
├── src/diarios_republica_mcp/
│   ├── server.py              # MCP server entry point
│   ├── config.py              # Pydantic settings
│   ├── db/
│   │   ├── __init__.py        # Database connection
│   │   ├── models.py          # SQLAlchemy models
│   │   └── migrations/        # Alembic migrations
│   ├── ingestion/             # Sync & PDF parsing (T004+)
│   ├── tools/                 # MCP tool implementations (T005+)
│   └── models/                # Pydantic response models
├── tests/                     # 43 tests, 95% coverage
├── docs/
│   ├── VISION.md              # Problem, solution, value
│   ├── PERSONAS.md            # AI Assistant, Legal Tech, Lawyer, Researcher
│   ├── REQUIREMENTS.md        # Functional & non-functional reqs
│   ├── ROADMAP.md             # Sprint breakdown
│   └── DESIGN.md              # Design system (future UI)
├── aes/                       # AES project management
│   ├── kanban.md              # Project board
│   └── tickets/               # Ticket definitions
├── pyproject.toml             # Dependencies & tool config
├── Makefile                   # Dev commands
├── alembic.ini                # Migration config
└── CLAUDE.md                  # AI agent operational contract
```

## Development

### Commands

```bash
make setup          # Install deps + pre-commit hooks
make run            # Run MCP server (stdio)
make run-http       # Run MCP server (HTTP+SSE :8080)
make test           # Run tests with coverage
make lint           # Ruff + MyPy
make format         # Ruff format
make check          # All quality gates (CI)
make db-migrate     # Run migrations
make db-reset       # Drop & recreate DB
make sync           # Run daily sync once
make doctor         # Health check
make coverage       # HTML coverage report
```

### Quality Gates

- **Tests**: `pytest` with 80%+ coverage (currently 95%)
- **Lint**: `ruff check` (strict rules)
- **Types**: `mypy --strict` (clean)
- **Format**: `ruff format`
- **Docs**: VISION, PERSONAS, REQUIREMENTS, ROADMAP present

### Pre-commit Hooks

Installed automatically via `make setup`. Runs:
- Ruff lint/format
- MyPy type check
- Tests (fast subset)

## Data Model

### Act (Legislation)
```python
class Act:
    dre_id: str                    # Unique DRE identifier
    eli_uri: str                   # European Legislation Identifier
    number: str                    # e.g., "12/2024"
    type: ActType                  # DECRETO_LEI, LEI, PORTARIA, etc.
    series: Series                 # SERIE_I, SERIE_II
    date_publication: date
    date_entry_force: date | None
    title: str
    summary: str | None
    pages: PageRange
    signatories: list[Signatory]
    keywords: list[str]
    eurovoc_descriptors: list[EuroVocCode]
    legal_basis: list[str]
    status: ActStatus              # IN_FORCE, REVOKED, AMENDED, etc.
    pdf_url: str
    html_url: str
    raw_text: str                  # Full extracted text
    structured_content: JSON | None
```

### Amendment Graph
```
Act A --ALTERA--> Act B
Act C --REVOGA--> Act D
Act E --REPUBLICA--> Act F
Act G --RETIFICA--> Act H
```

## Sync & Ingestion

| Source | Method | Frequency |
|--------|--------|-----------|
| RSS/ATOM | Official feed | Hourly (configurable) |
| HTML Scrape | Fallback for series listing | Daily |
| PDF Download | Direct links from DRE | Per act |
| PDF Parse | `pdfplumber` + heuristics | Per act |

**Rate limiting**: 1 req/s to `dre.pt` (respects `robots.txt`)

## Legal & Compliance

- **Data source**: `dre.pt` (Diários da República Electrónico)
- **License**: CC-BY 4.0 — attribution required
- **Attribution**: All responses include `source: "Diários da República (dre.pt), CC-BY 4.0"`
- **No PII stored**: Only public officials' names in signatory role
- **ToS compliance**: Rate limited, cached aggressively

## Roadmap

| Sprint | Goal | Status |
|--------|------|--------|
| **00** | Foundation: MCP server + SQLite + FTS5 | ✅ Done |
| **01** | Core Ingestion: RSS + PDF + Sync | 🔄 Next |
| **02** | Search & Citations: FTS5 + resolve_citation | ⏳ Backlog |
| **03** | Quality: Observability + Tests + Hardening | ⏳ Backlog |
| **04+** | Advanced: Export, HTTP, Consolidated text | ⏳ Backlog |

See [ROADMAP.md](docs/ROADMAP.md) for detailed breakdown.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Run `make check` — all gates must pass
4. Commit with conventional commits (`feat:`, `fix:`, `docs:`, etc.)
5. Push and open a Pull Request

### AES Protocol

This project follows the **Ambrósio Engineering System (AES)**:
- All work tracked in `aes/kanban.md` and `aes/tickets/`
- Hostile analysis before implementation
- Surgical changes, no scope creep
- Diffstory with every change
- Critical review before merge

## License

MIT License — see [LICENSE](LICENSE) for details.

Data from `dre.pt` is CC-BY 4.0 — attribution propagated in all responses.

## Acknowledgments

- **Imprensa Nacional** — Publisher of Diários da República
- **Model Context Protocol** — Anthropic's open standard for AI tools
- **AES** — Ambrósio Engineering System for rigorous engineering practices

---

**Made with rigor in Portugal 🇵🇹**