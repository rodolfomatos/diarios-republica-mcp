# Vision

## Problem

Accessing and querying the **Diários da República** (Portuguese Official Gazette) is currently fragmented, manual, and developer-hostile:

1. **No programmatic API** — The official website (dre.pt) offers only web search, no public REST/GraphQL/gRPC API for structured access to legislation, decrees, regulations, and official notices.

2. **Legal professionals, researchers, journalists, and developers** waste hours manually searching, downloading PDFs, parsing content, and cross-referencing legislation. This is error-prone and doesn't scale.

3. **No MCP integration** — AI assistants (Claude, Cursor, etc.) cannot natively query Portuguese legislation. Every query requires manual copy-paste from the website, breaking the agentic workflow.

4. **Historical data is locked in PDFs** — Decades of legislation exist only as scanned PDFs with poor OCR, making full-text search, version tracking, and legal analysis extremely difficult.

**If not solved:** Portuguese legal tech remains stagnant; AI assistants cannot reliably answer questions about Portuguese law; compliance automation is impossible; legal research remains a manual craft.

## Solution

Build a **Model Context Protocol (MCP) server** that exposes Diários da República as a first-class tool for AI assistants:

- **MCP Tools** for searching, fetching, and analyzing legislation by number, date, keyword, entity, or legal domain
- **Structured data layer** — Parse PDFs/HTML into typed schemas (acts, decrees, regulations, rectifications, declarations) with metadata: number, date, series, pages, signatories, legal basis, keywords, EuroVoc descriptors
- **Version tracking** — Track republications, rectifications, amendments, and revocations as first-class relations
- **Incremental sync** — Daily/hourly sync from dre.pt RSS/ATOM feeds and web scraping, storing in a local database (SQLite/PostgreSQL) with full-text search (FTS5 / pg_trgm)
- **Citation resolution** — Resolve "Decreto-Lei n.º 123/2024" → full text + metadata + current status (in force / revoked / amended)
- **Legal domain tagging** — Auto-classify by area (labor, tax, administrative, constitutional, etc.) using EuroVoc/CLERI thesaurus

## Value

| Metric | Target |
|--------|--------|
| **Query latency (cached)** | < 200ms p95 |
| **Sync freshness** | < 2h after publication on dre.pt |
| **Coverage** | All Series I & II from 2000+ (Series I from 1976) |
| **Parse accuracy** | > 95% structured extraction on recent PDFs |
| **MCP adoption** | Usable from Claude Code, Cursor, Continue, any MCP client |

**Success criteria:**
- AI assistant can answer: *"What does Decreto-Lei 12/2024 say about remote work?"* → returns structured answer with citations
- Legal tech startup can build compliance checker on top without scraping
- Researcher can query: *"Show all labor law changes in 2023 affecting working hours"* → returns structured timeline