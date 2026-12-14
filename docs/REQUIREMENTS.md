# Requirements

## Functional Requirements

### FR-1: MCP Server Core
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-1.1 | Implement MCP `initialize`, `tools/list`, `tools/call` per MCP spec 2024-11-05 | MUST |
| FR-1.2 | Transport: stdio (primary), HTTP+SSE (optional for remote clients) | MUST |
| FR-1.3 | Tool: `search_legislation(query, filters?, pagination?)` → `SearchResults` | MUST |
| FR-1.4 | Tool: `get_act(identifier, version?)` → `Act` (full text + metadata) | MUST |
| FR-1.5 | Tool: `get_versions(act_id)` → `VersionTimeline` (all republications, amendments, rectifications) | MUST |
| FR-1.6 | Tool: `resolve_citation(text)` → `ResolvedCitation[]` (extract and resolve "Decreto-Lei n.º 12/2024") | MUST |
| FR-1.7 | Tool: `get_daily_changes(date)` → `ChangeFeed` (acts published, amended, revoked on date) | SHOULD |
| FR-1.8 | Tool: `export_corpus(filters, format)` → streaming JSONL/Parquet (bulk access) | COULD |

### FR-2: Data Ingestion & Sync
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-2.1 | Fetch new publications from dre.pt RSS/ATOM feed (official) | MUST |
| FR-2.2 | Fallback: HTML scrape `https://dre.pt/dre/legislacao-consolidada` for series listing | MUST |
| FR-2.3 | Download PDF for each act (Series I: `dre.pt/dre/*/pdf`, Series II: similar) | MUST |
| FR-2.4 | Parse PDF → structured `Act` schema (see Data Model) | MUST |
| FR-2.5 | Extract metadata: DRE number, ELI URI, title, series, date, pages, signatories, keywords, EuroVoc | MUST |
| FR-2.6 | Detect and parse: rectifications (`Retificação`), republications (`Republicação`), amendments (`Alteração`), revocations (`Revogação`) | MUST |
| FR-2.7 | Build amendment graph: `act_A --amends--> act_B`, `act_C --revokes--> act_D` | MUST |
| FR-2.8 | Incremental sync: daily cron, idempotent, resume on failure | MUST |
| FR-2.9 | Historical backfill: script to backfill from 2000 (or 1976 for Series I) | SHOULD |

### FR-3: Data Model (Core Entities)
```python
# Minimal schema (Pydantic models)
class ActBase(BaseModel):
    dre_id: str                    # e.g., "123456789"
    eli_uri: str                   # e.g., "https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre"
    number: str                    # "12/2024"
    type: ActType                  # DECRETO_LEI, LEI, DECRETO_REGULAMENTAR, PORTARIA, DESPACHO, DECLARACAO_RETIFICACAO, REPUBLICACAO, etc.
    series: Series                 # SERIE_I, SERIE_II
    date_publication: date
    date_entry_force: date | None
    title: str
    summary: str | None
    pages: PageRange               # start, end
    signatories: list[Signatory]   # name, role (PM, Minister, President)
    keywords: list[str]
    eurovoc_descriptors: list[EuroVocCode]
    legal_basis: list[str]         # cited laws authorizing this act
    status: ActStatus              # IN_FORCE, REVOKED, AMENDED, CONSOLIDATED
    pdf_url: str
    html_url: str
    raw_text: str                  # full extracted text
    structured_content: StructuredContent | None  # articles, annexes, tables parsed

class VersionTimeline(BaseModel):
    act_id: str
    versions: list[ActVersion]     # ordered by date, each with changelog summary

class AmendmentEdge(BaseModel):
    source_act_id: str
    target_act_id: str
    amendment_type: AmendmentType  # ALTERA, REVOGA, REPUBLICA, RETIFICA, ADITA, SUBSTITUI
    source_article: str | None     # e.g., "Artigo 5.º"
    target_article: str | None
    description: str
```

### FR-4: Search & Query
| ID | Requirement | Priority |
|----|-------------|----------|
| FR-4.1 | Full-text search (Portuguese stemmer, stopwords) on `raw_text`, `title`, `summary` | MUST |
| FR-4.2 | Filter by: type, series, date range, status, signatory, keyword, EuroVoc | MUST |
| FR-4.3 | Filter by legal domain (labor, tax, admin, constitutional, health, environment, etc.) | MUST |
| FR-4.4 | Citation extraction from free text → resolve to `Act` | MUST |
| FR-4.5 | "Similar acts" by EuroVoc / keyword overlap | SHOULD |
| FR-4.6 | "What changed" query: given act + date range → show amendments in period | SHOULD |

### FR-5: MCP Tool Schemas (Example)
```json
// tools/list response
{
  "tools": [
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
              "type": { "type": "array", "items": { "type": "string", "enum": ["DECRETO_LEI", "LEI", "PORTARIA", ...] } },
              "series": { "type": "array", "items": { "type": "string", "enum": ["SERIE_I", "SERIE_II"] } },
              "date_from": { "type": "string", "format": "date" },
              "date_to": { "type": "string", "format": "date" },
              "status": { "type": "array", "items": { "type": "string", "enum": ["IN_FORCE", "REVOKED", "AMENDED"] } },
              "legal_domain": { "type": "array", "items": { "type": "string" } }
            }
          },
          "page": { "type": "integer", "default": 1 },
          "page_size": { "type": "integer", "default": 20, "maximum": 100 }
        },
        "required": ["query"]
      }
    },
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
    // ... get_versions, resolve_citation, get_daily_changes
  ]
}
```

---

## Non-Functional Requirements

### NFR-1: Performance
| Metric | Target | Measurement |
|--------|--------|-------------|
| MCP tool call latency (cached) | p50 < 100ms, p95 < 200ms | Local SQLite FTS5 |
| MCP tool call latency (uncached) | p95 < 2s | PDF fetch + parse |
| Sync throughput | > 50 acts/min | Daily cron |
| Search latency (100k acts) | p95 < 500ms | FTS5 + trigram index |
| Memory usage (idle) | < 200 MB | Python process |
| Memory usage (parsing PDF) | < 1 GB peak | Streaming parse |

### NFR-2: Reliability
| Requirement | Target |
|-------------|--------|
| Sync success rate | > 99.5% (alert on failure) |
| Parse success rate (recent PDFs) | > 95% |
| Parse success rate (pre-2010 scanned) | > 70% (best effort) |
| Uptime (MCP server) | 99.9% (stdio: process restart < 1s) |
| Data consistency | Amendment graph acyclic (validate on sync) |

### NFR-3: Security & Compliance
| Requirement | Detail |
|-------------|--------|
| No secrets in code | API keys via env vars only |
| dre.pt ToS compliance | Respect `robots.txt`, rate limit (1 req/s), cache aggressively |
| License | Data: CC-BY 4.0 (dre.pt) — propagate attribution; Code: MIT |
| No PII storage | Only public officials' names in signatory role |
| Input validation | All MCP tool inputs validated via Pydantic |

### NFR-4: Observability
| Requirement | Detail |
|-------------|--------|
| Structured logging | JSON lines: timestamp, level, tool, act_id, latency_ms, status |
| Metrics (Prometheus) | `mcp_calls_total`, `mcp_latency_seconds`, `sync_acts_total`, `parse_failures_total` |
| Health endpoint | `/health` (if HTTP transport) — checks DB, last sync time |
| Audit log | Every `get_act` with identifier logged (for usage analytics) |

### NFR-5: Maintainability
| Requirement | Detail |
|-------------|--------|
| Test coverage | > 80% unit, > 60% integration |
| Type safety | `mypy --strict` passes |
| Linting | `ruff` clean |
| Documentation | Every public function has docstring; README with quickstart |
| Dependency policy | Minimal deps; pin versions; `pip-audit` in CI |

---

## Data Sources & Legal Basis

| Source | URL | License | Access Method |
|--------|-----|---------|---------------|
| Diários da República (official) | `https://dre.pt` | CC-BY 4.0 | RSS/ATOM + HTML scrape + PDF download |
| ELI (European Legislation Identifier) | `https://eur-lex.europa.eu/eli-registry` | Public | Dereference ELI URIs |
| EuroVoc Thesaurus | `https://op.europa.eu/en/web/eu-vocabularies/eurovoc` | CC-BY 4.0 | Download SKOS/RDF |
| CLERI (Classificação de Legislação em República) | `https://dre.pt/cleri` | Public | Download CSV/JSON |

**Attribution requirement:** Every response must include `source: "Diários da República (dre.pt), CC-BY 4.0"`

---

## Out of Scope (v1)
- Jurisprudence integration (STJ, TC, TCA decisions)
- Consolidated text generation (merge all amendments into current version) — v2
- Multi-language (English translation) — v2
- Web UI / dashboard — separate project
- Authentication / multi-tenancy — single-user MCP server
- Real-time push (WebSocket) — polling is sufficient