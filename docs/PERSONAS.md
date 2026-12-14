# Personas

## Primary: AI Assistant (MCP Client)

**Who:** Claude, Cursor, Continue, GitHub Copilot, or any MCP-compatible agent
**Goal:** Answer user questions about Portuguese legislation accurately, with citations
**Needs:**
- Fast, reliable tool calls (`search_legislation`, `get_act`, `get_versions`, `resolve_citation`)
- Structured responses (JSON) with stable schemas
- Clear error modes (not found, ambiguous, parse failure)
- Rate limits and caching hints

**Pain points today:**
- Hallucinates legislation numbers
- Cannot verify if a law is still in force
- No access to historical versions

---

## Secondary: Legal Tech Developer

**Who:** Startup building compliance automation, contract analysis, regulatory tracking
**Goal:** Build products on top of reliable legislation data
**Needs:**
- Webhook / polling for changes (new acts, amendments, revocations)
- Bulk export (JSONL, Parquet) for ML training
- API for "what changed since date X in domain Y"
- Stable identifiers (DRE ID, ELI URI) for cross-system linking

**Pain points today:**
- Scraping dre.pt is fragile and ToS-grey
- No change feed — must re-scrape everything
- PDF parsing is a nightmare (tables, columns, watermarks, scanned pages)

---

## Tertiary: Legal Professional (Lawyer, Notary, Judge)

**Who:** Practitioners who need to verify current law, track amendments, find precedents
**Goal:** "Is this article still in force? What amended it? Show me the version from 2020."
**Needs:**
- Human-readable output (Markdown, PDF) alongside JSON
- Version timeline visualization
- Cross-references to jurisprudence (future: integrate with DGSI/STJ databases)
- Offline-capable cache for courtroom use

**Pain points today:**
- dre.pt search is slow, no advanced filters
- Hard to track "rectificações" and "republicações"
- No "legislation as code" — can't diff versions programmatically

---

## Quaternary: Academic Researcher (Legal History, Political Science)

**Who:** PhD students, professors studying legislative evolution
**Goal:** Analyze trends: "How has environmental law vocabulary changed 2000-2024?"
**Needs:**
- Full corpus download (with license compliance)
- NLP-ready text (cleaned, segmented, metadata-rich)
- EuroVoc/CLERI descriptors for topic modeling
- Citation network (act A amends act B revokes act C)

**Pain points today:**
- No bulk access — must scrape one by one
- OCR quality varies wildly pre-2010
- No structured amendment graph

---

## Non-Goals (Explicitly NOT Personas)

- **General public citizen** — "What are my rights?" → Use ePortugal, not raw legislation
- **Legislative drafter** — Needs authoring tools, not query tools
- **Official publisher (Imprensa Nacional)** — They produce the data; we consume it