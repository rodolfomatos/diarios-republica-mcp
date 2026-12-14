# Design — diarios-republica-mcp

This document defines the design system for the MCP server API, data schemas,
and any future UI components (dashboard, admin panel).

---

## API Design Principles

| Principle | Description |
|-----------|-------------|
| **Schema-first** | All MCP tools defined by JSON Schema (Pydantic models) |
| **Stable contracts** | Tool names, parameters, responses versioned separately |
| **Error as data** | Errors returned as structured objects, never exceptions |
| **Idempotent reads** | `get_act`, `search_legislation` safe to retry |
| **Explicit pagination** | All list operations support `page`/`page_size` |

---

## MCP Tool Contracts

### search_legislation

```json
{
  "name": "search_legislation",
  "description": "Search Diários da República for legislation",
  "inputSchema": {
    "type": "object",
    "properties": {
      "query": { "type": "string", "description": "Free text search (Portuguese)" },
      "filters": {
        "type": "object",
        "properties": {
          "type": { "type": "array", "items": { "type": "string", "enum": ["DECRETO_LEI", "LEI", "PORTARIA", "DECRETO_REGULAMENTAR", "DESPACHO", "DECLARACAO_RETIFICACAO", "REPUBLICACAO", "DECLARACAO", "RESOLUCAO", "REGULAMENTO", "OUTRO"] } },
          "series": { "type": "array", "items": { "type": "string", "enum": ["SERIE_I", "SERIE_II"] } },
          "date_from": { "type": "string", "format": "date" },
          "date_to": { "type": "string", "format": "date" },
          "status": { "type": "array", "items": { "type": "string", "enum": ["IN_FORCE", "REVOKED", "AMENDED", "CONSOLIDATED", "SUPERSEDED"] } },
          "legal_domain": { "type": "array", "items": { "type": "string" } }
        }
      },
      "page": { "type": "integer", "default": 1, "minimum": 1 },
      "page_size": { "type": "integer", "default": 20, "minimum": 1, "maximum": 100 }
    },
    "required": ["query"]
  }
}
```

**Response:**
```json
{
  "results": [
    {
      "dre_id": "123456789",
      "eli_uri": "https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
      "number": "12/2024",
      "type": "DECRETO_LEI",
      "series": "SERIE_I",
      "date_publication": "2024-01-15",
      "title": "Decreto-Lei n.º 12/2024",
      "summary": "Regime de trabalho remoto",
      "status": "IN_FORCE",
      "legal_domain": ["labor"],
      "score": 0.95
    }
  ],
  "total": 42,
  "page": 1,
  "page_size": 20
}
```

### get_act

```json
{
  "name": "get_act",
  "description": "Get full act by DRE ID, ELI URI, or number (e.g., '12/2024')",
  "inputSchema": {
    "type": "object",
    "properties": {
      "identifier": { "type": "string" },
      "version": { "type": "string", "description": "Specific version date (YYYY-MM-DD) or 'latest'" }
    },
    "required": ["identifier"]
  }
}
```

**Response:**
```json
{
  "act": {
    "dre_id": "123456789",
    "eli_uri": "https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
    "number": "12/2024",
    "type": "DECRETO_LEI",
    "series": "SERIE_I",
    "date_publication": "2024-01-15",
    "date_entry_force": "2024-02-01",
    "title": "Decreto-Lei n.º 12/2024",
    "summary": "Regime de trabalho remoto",
    "pages_start": 1,
    "pages_end": 10,
    "signatories": [{"name": "Primeiro-Ministro", "role": "PM"}],
    "keywords": ["trabalho remoto", "direito laboral"],
    "eurovoc_descriptors": ["4216", "5231"],
    "legal_basis": ["Constituição, Art. 198"],
    "status": "IN_FORCE",
    "pdf_url": "https://dre.pt/dre/123456789/pdf",
    "html_url": "https://dre.pt/dre/123456789/html",
    "raw_text": "Texto completo do decreto-lei...",
    "structured_content": {
      "articles": [
        {"number": "1", "title": "Objeto", "text": "..."},
        {"number": "2", "title": "Âmbito", "text": "..."}
      ],
      "annexes": []
    }
  },
  "source": "Diários da República (dre.pt), CC-BY 4.0"
}
```

### get_versions

```json
{
  "name": "get_versions",
  "description": "Get version timeline for an act",
  "inputSchema": {
    "type": "object",
    "properties": {
      "act_id": { "type": "string" }
    },
    "required": ["act_id"]
  }
}
```

**Response:**
```json
{
  "act_id": "123456789",
  "versions": [
    {
      "version_date": "2024-01-15",
      "changelog": "Publicação original",
      "is_current": false
    },
    {
      "version_date": "2024-06-20",
      "changelog": "Altera o artigo 5.º (trabalho remoto)",
      "is_current": true
    }
  ]
}
```

### resolve_citation

```json
{
  "name": "resolve_citation",
  "description": "Extract and resolve citations from free text",
  "inputSchema": {
    "type": "object",
    "properties": {
      "text": { "type": "string" }
    },
    "required": ["text"]
  }
}
```

**Response:**
```json
{
  "citations": [
    {
      "original_text": "Decreto-Lei n.º 12/2024",
      "resolved": {
        "dre_id": "123456789",
        "number": "12/2024",
        "title": "Decreto-Lei n.º 12/2024",
        "confidence": 0.99
      }
    },
    {
      "original_text": "Portaria 300/2023",
      "resolved": null,
      "confidence": 0.0,
      "reason": "NOT_FOUND"
    }
  ]
}
```

---

## Data Schema Design

### Core Enums

```python
# Act Types (from Portuguese legislation)
class ActType(StrEnum):
    DECRETO_LEI = "DECRETO_LEI"
    LEI = "LEI"
    DECRETO_REGULAMENTAR = "DECRETO_REGULAMENTAR"
    PORTARIA = "PORTARIA"
    DESPACHO = "DESPACHO"
    DECLARACAO_RETIFICACAO = "DECLARACAO_RETIFICACAO"
    REPUBLICACAO = "REPUBLICACAO"
    DECLARACAO = "DECLARACAO"
    RESOLUCAO = "RESOLUCAO"
    REGULAMENTO = "REGULAMENTO"
    OUTRO = "OUTRO"

# Series
class Series(StrEnum):
    SERIE_I = "SERIE_I"   # Laws, decrees
    SERIE_II = "SERIE_II" # Regulations, appointments

# Status
class ActStatus(StrEnum):
    IN_FORCE = "IN_FORCE"
    REVOKED = "REVOKED"
    AMENDED = "AMENDED"
    CONSOLIDATED = "CONSOLIDATED"
    SUPERSEDED = "SUPERSEDED"

# Amendment Types
class AmendmentType(StrEnum):
    ALTERA = "ALTERA"
    REVOGA = "REVOGA"
    REPUBLICA = "REPUBLICA"
    RETIFICA = "RETIFICA"
    ADITA = "ADITA"
    SUBSTITUI = "SUBSTITUI"
    REVOGA_PARCIAL = "REVOGA_PARCIAL"
```

### Legal Domain Taxonomy

Uses **EuroVoc micro-thesaurus** + **CLERI** (Classificação de Legislação em República) as fallback:

| Domain | EuroVoc Code | CLERI Code | Examples |
|--------|--------------|------------|----------|
| Labor | 4216 | 05 | Trabalho, emprego, segurança social |
| Tax | 2441 | 04 | IRS, IRC, IVA, impostos |
| Administrative | 0421 | 01 | Administração pública, contratos |
| Constitutional | 0436 | 02 | Direitos fundamentais, organização do Estado |
| Health | 2841 | 06 | Saúde, medicamentos, hospitais |
| Environment | 5231 | 08 | Ambiente, ordenamento território |
| Education | 3236 | 07 | Ensino, universidades, graus |
| Justice | 1236 | 03 | Tribunais, processo, penal |
| Finance | 2426 | 09 | Orçamento, contabilidade pública |
| Transport | 4806 | 10 | Transportes, mobilidade |

---

## Visual Design (Future UI)

If a web dashboard is built later, it follows the AES Design System:

### Color Palette

| Role | Dark | Light |
|------|------|-------|
| Background | #0a0a0a | #ffffff |
| Surface | #171717 | #f5f5f5 |
| Border | #262626 | #e5e5e5 |
| Text primary | #fafafa | #171717 |
| Text muted | #737373 | #737373 |
| Accent (green) | #22c55e | #22c55e |
| Destructive (red) | #ef4444 | #ef4444 |
| Warning (amber) | #f59e0b | #f59e0b |
| Info (blue) | #3b82f6 | #3b82f6 |

### Typography

- **Font**: `Inter, system-ui, -apple-system, sans-serif`
- **Mono**: `JetBrains Mono, Fira Code, monospace`

| Element | Size | Weight | Line Height |
|---------|------|--------|-------------|
| Display | 32px | 700 | 1.1 |
| H1 | 24px | 600 | 1.2 |
| H2 | 20px | 600 | 1.3 |
| Body | 14px | 400 | 1.5 |
| Small | 12px | 400 | 1.4 |
| Code | 13px | 400 | 1.4 |

### Spacing

4px base unit: `4, 8, 16, 24, 32, 48, 64px`

### Icons

- **Library**: Lucide React (or Heroicons)
- **No emojis** in source code
- **Semantic mapping**: search → `Search`, law → `Scale`, version → `GitBranch`, etc.

### Components (Future)

| Component | Purpose |
|-----------|---------|
| `ActCard` | Search result card with title, type, date, score |
| `ActDetail` | Full act view with tabs (Text, Versions, Amendments) |
| `VersionTimeline` | Vertical timeline with changelog |
| `AmendmentGraph` | Interactive DAG visualization |
| `CitationHighlighter` | Inline citation resolution in text |
| `SearchFacets` | Filter sidebar (type, series, domain, date) |
| `SyncStatus` | Last sync, next sync, acts processed |

---

## Do's and Don'ts

### Do's

- [x] Use semantic HTML elements
- [x] Use Lucide/Heroicons for all icons
- [x] Follow 4px spacing grid
- [x] Use CSS custom properties for theming
- [x] Prefer native form controls
- [x] Dark mode by default, light mode toggle
- [x] Attribution visible: "Fonte: Diários da República (dre.pt), CC-BY 4.0"

### Don'ts

- [x] No emojis in source code (`.tsx`, `.py`, `.css`)
- [x] No arbitrary colors (use palette only)
- [x] No inline styles (use CSS classes)
- [x] No `!important` without comment
- [x] No fixed breakpoints (use container queries)
- [x] No external font requests (self-host Inter)

---

## MCP Client Integration

### Claude Code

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

### Cursor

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

### Continue.dev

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

### HTTP+SSE (Remote)

```bash
# Server
make run-http  # Runs on :8080

# Client config
{
  "mcpServers": {
    "diarios-republica": {
      "url": "http://localhost:8080/mcp"
    }
  }
}
```

---

## Versioning Strategy

| Component | Versioning |
|-----------|------------|
| MCP Protocol | Fixed to 2024-11-05 |
| Tool Schemas | Semantic version in tool `description` |
| Data Schema | Alembic migrations (DB), Pydantic models (API) |
| Sync Engine | Internal, no external versioning |

---

## Accessibility (Future UI)

- **WCAG 2.1 AA** minimum
- **Keyboard navigation** for all interactive elements
- **Screen reader** labels on all inputs/buttons
- **Color contrast** 4.5:1 minimum
- **Focus indicators** visible on all focusable elements
- **Reduced motion** respect `prefers-reduced-motion`