"""
SQLAlchemy models for Diários da República database.

Defines the ORM models for acts, versions, amendments, and sync logs.
"""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    JSON,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class ActType(enum.StrEnum):
    """Types of legislative acts."""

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


class Series(enum.StrEnum):
    """Diário da República series."""

    SERIE_I = "SERIE_I"
    SERIE_II = "SERIE_II"


class ActStatus(enum.StrEnum):
    """Current status of an act."""

    IN_FORCE = "IN_FORCE"
    REVOKED = "REVOKED"
    AMENDED = "AMENDED"
    CONSOLIDATED = "CONSOLIDATED"
    SUPERSEDED = "SUPERSEDED"


class AmendmentType(enum.StrEnum):
    """Types of amendments between acts."""

    ALTERA = "ALTERA"
    REVOGA = "REVOGA"
    REPUBLICA = "REPUBLICA"
    RETIFICA = "RETIFICA"
    ADITA = "ADITA"
    SUBSTITUI = "SUBSTITUI"
    REVOGA_PARCIAL = "REVOGA_PARCIAL"


class Act(Base):
    """Main legislation act."""

    __tablename__ = "acts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    dre_id = Column(String, unique=True, nullable=False, index=True)
    eli_uri = Column(String, unique=True, nullable=False, index=True)
    number = Column(String, nullable=False, index=True)  # e.g., "12/2024"
    type = Column(Enum(ActType), nullable=False, index=True)
    series = Column(Enum(Series), nullable=False, index=True)
    date_publication = Column(Date, nullable=False, index=True)
    date_entry_force = Column(Date, nullable=True)
    title = Column(String, nullable=False)
    summary = Column(Text, nullable=True)
    pages_start = Column(Integer, nullable=True)
    pages_end = Column(Integer, nullable=True)
    signatories = Column(JSON, nullable=True)  # list of {"name": str, "role": str}
    keywords = Column(JSON, nullable=True)  # list of strings
    eurovoc_descriptors = Column(JSON, nullable=True)  # list of EuroVoc codes
    legal_basis = Column(JSON, nullable=True)  # list of strings
    status = Column(
        Enum(ActStatus), nullable=False, default=ActStatus.IN_FORCE, index=True
    )
    pdf_url = Column(String, nullable=False)
    html_url = Column(String, nullable=False)
    raw_text = Column(Text, nullable=False)
    structured_content = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    versions = relationship(
        "ActVersion", back_populates="act", cascade="all, delete-orphan"
    )
    amendments_as_source = relationship(
        "Amendment",
        foreign_keys="Amendment.source_act_id",
        back_populates="source_act",
        cascade="all, delete-orphan",
    )
    amendments_as_target = relationship(
        "Amendment",
        foreign_keys="Amendment.target_act_id",
        back_populates="target_act",
        cascade="all, delete-orphan",
    )

    # Composite indexes for common queries
    __table_args__ = (
        Index("ix_acts_type_series_date", "type", "series", "date_publication"),
        Index("ix_acts_status_date", "status", "date_publication"),
        UniqueConstraint("dre_id", name="uq_acts_dre_id"),
        UniqueConstraint("eli_uri", name="uq_acts_eli_uri"),
    )

    def __repr__(self) -> str:
        return f"<Act(dre_id={self.dre_id}, number={self.number}, type={self.type})>"


class ActVersion(Base):
    """Historical version of an act."""

    __tablename__ = "act_versions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    act_id = Column(Integer, ForeignKey("acts.id", ondelete="CASCADE"), nullable=False, index=True)
    version_date = Column(Date, nullable=False)
    changelog = Column(Text, nullable=True)
    raw_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationship
    act = relationship("Act", back_populates="versions")

    __table_args__ = (
        Index("ix_act_versions_act_date", "act_id", "version_date"),
        UniqueConstraint("act_id", "version_date", name="uq_act_versions_act_date"),
    )

    def __repr__(self) -> str:
        return f"<ActVersion(act_id={self.act_id}, date={self.version_date})>"


class Amendment(Base):
    """Amendment relationship between two acts."""

    __tablename__ = "amendments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_act_id = Column(
        Integer, ForeignKey("acts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_act_id = Column(
        Integer, ForeignKey("acts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    amendment_type = Column(Enum(AmendmentType), nullable=False)
    source_article = Column(String, nullable=True)
    target_article = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    source_act = relationship(
        "Act", foreign_keys=[source_act_id], back_populates="amendments_as_source"
    )
    target_act = relationship(
        "Act", foreign_keys=[target_act_id], back_populates="amendments_as_target"
    )

    __table_args__ = (
        Index("ix_amendments_source_target", "source_act_id", "target_act_id"),
        Index("ix_amendments_type", "amendment_type"),
    )

    def __repr__(self) -> str:
        return f"<Amendment(source={self.source_act_id}, target={self.target_act_id}, type={self.amendment_type})>"


class SyncLog(Base):
    """Log of sync operations for audit and debugging."""

    __tablename__ = "sync_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    sync_type = Column(String, nullable=False)  # "daily", "backfill", "manual"
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    status = Column(String, nullable=False)  # "running", "completed", "failed"
    acts_processed = Column(Integer, default=0)
    acts_created = Column(Integer, default=0)
    acts_updated = Column(Integer, default=0)
    acts_failed = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    sync_metadata = Column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_sync_log_started", "started_at"),
        Index("ix_sync_log_status", "status"),
    )

    def __repr__(self) -> str:
        return f"<SyncLog(id={self.id}, type={self.sync_type}, status={self.status})>"
