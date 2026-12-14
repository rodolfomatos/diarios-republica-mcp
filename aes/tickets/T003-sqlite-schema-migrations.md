---
ticket: T003
title: SQLite schema + migrations (acts, versions, amendments, FTS5)
sprint: sprint-00
priority: high
status: in-progress
created: 2026-12-14
---

# T003 — SQLite Schema + Migrations

## Context
Need a robust database schema to store:
- Acts (legislation) with all metadata
- Version timeline for each act
- Amendment graph (relations between acts)
- Full-text search index (FTS5)

This is the foundation for all query tools.

## Acceptance Criteria
- [ ] SQLAlchemy models for Act, ActVersion, Amendment, SyncLog
- [ ] Alembic migration script creating all tables
- [ ] FTS5 virtual table for full-text search on act content
- [ ] Triggers to keep FTS5 in sync with acts table
- [ ] Indexes on common query paths (dre_id, eli_uri, date, type, status)
- [ ] `make db-migrate` runs successfully
- [ ] `make db-reset` recreates schema cleanly
- [ ] Models pass Pydantic validation (integration with config)

## Scope
**In scope:**
- `src/diarios_republica_mcp/db/models.py` — SQLAlchemy models
- `src/diarios_republica_mcp/db/schema.py` — Pydantic models matching DB
- `src/diarios_republica_mcp/db/migrations/` — Alembic migrations
- `src/diarios_republica_mcp/db/__init__.py` — Database connection/session
- Alembic config in `pyproject.toml` (already done)

**Out of scope:**
- Sync logic (T008+)
- PDF parsing (T004)
- Tool implementations (T005, T006)

## Dependencies
- T001, T002, T007 — DONE
- SQLAlchemy 2.0+, aiosqlite, alembic (already in pyproject.toml)

## Rollback
Delete `src/diarios_republica_mcp/db/` and revert alembic config if needed.

## Known Risks
- FTS5 triggers can be tricky — test thoroughly
- SQLite FTS5 requires `sqlite3` compiled with FTS5 (standard on most systems)
- Async SQLAlchemy patterns differ from sync — use `AsyncSession` consistently

## Notes
Schema design per REQUIREMENTS.md FR-3:

```python
# Core entities
class Act(Base):
    __tablename__ = "acts"
    id = Column(Integer, primary_key=True)
    dre_id = Column(String, unique=True, nullable=False, index=True)
    eli_uri = Column(String, unique=True, nullable=False, index=True)
    number = Column(String, nullable=False, index=True)  # "12/2024"
    type = Column(Enum(ActType), nullable=False, index=True)
    series = Column(Enum(Series), nullable=False, index=True)
    date_publication = Column(Date, nullable=False, index=True)
    date_entry_force = Column(Date, nullable=True)
    title = Column(String, nullable=False)
    summary = Column(Text, nullable=True)
    pages_start = Column(Integer, nullable=True)
    pages_end = Column(Integer, nullable=True)
    signatories = Column(JSON, nullable=True)  # list of {name, role}
    keywords = Column(JSON, nullable=True)
    eurovoc_descriptors = Column(JSON, nullable=True)
    legal_basis = Column(JSON, nullable=True)
    status = Column(Enum(ActStatus), nullable=False, default=ActStatus.IN_FORCE, index=True)
    pdf_url = Column(String, nullable=False)
    html_url = Column(String, nullable=False)
    raw_text = Column(Text, nullable=False)
    structured_content = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ActVersion(Base):
    __tablename__ = "act_versions"
    id = Column(Integer, primary_key=True)
    act_id = Column(Integer, ForeignKey("acts.id"), nullable=False, index=True)
    version_date = Column(Date, nullable=False)
    changelog = Column(Text, nullable=True)
    raw_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Amendment(Base):
    __tablename__ = "amendments"
    id = Column(Integer, primary_key=True)
    source_act_id = Column(Integer, ForeignKey("acts.id"), nullable=False, index=True)
    target_act_id = Column(Integer, ForeignKey("acts.id"), nullable=False, index=True)
    amendment_type = Column(Enum(AmendmentType), nullable=False)
    source_article = Column(String, nullable=True)
    target_article = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

# FTS5 virtual table (created via raw SQL in migration)
# CREATE VIRTUAL TABLE acts_fts USING fts5(
#     dre_id, title, summary, raw_text,
#     content='acts', content_rowid='id'
# );

# Triggers to sync FTS5
```

Enums:
- ActType: DECRETO_LEI, LEI, DECRETO_REGULAMENTAR, PORTARIA, DESPACHO, DECLARACAO_RETIFICACAO, REPUBLICACAO, etc.
- Series: SERIE_I, SERIE_II
- ActStatus: IN_FORCE, REVOKED, AMENDED, CONSOLIDATED, SUPERSEDED
- AmendmentType: ALTERA, REVOGA, REPUBLICA, RETIFICA, ADITA, SUBSTITUI, REVOGA_PARCIAL