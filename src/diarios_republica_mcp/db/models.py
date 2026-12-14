"""
SQLAlchemy models for Diários da República database.

Defines the ORM models for acts, versions, amendments, and sync logs.
"""

from __future__ import annotations

import enum
from datetime import date, datetime
from typing import Any, Optional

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
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for SQLAlchemy models."""
    pass


class ActType(str, enum.Enum):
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


class Series(str, enum.Enum):
    """Diário da República series."""

    SERIE_I = "SERIE_I"
    SERIE_II = "SERIE_II"


class ActStatus(str, enum.Enum):
    """Current status of an act."""

    IN_FORCE = "IN_FORCE"
    REVOKED = "REVOKED"
    AMENDED = "AMENDED"
    CONSOLIDATED = "CONSOLIDATED"
    SUPERSEDED = "SUPERSEDED"


class AmendmentType(str, enum.Enum):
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

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dre_id: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    eli_uri: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    number: Mapped[str] = mapped_column(String, nullable=False, index=True)
    type: Mapped[ActType] = mapped_column(Enum(ActType), nullable=False, index=True)
    series: Mapped[Series] = mapped_column(Enum(Series), nullable=False, index=True)
    date_publication: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    date_entry_force: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pages_start: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    pages_end: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    signatories: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    keywords: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    eurovoc_descriptors: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    legal_basis: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    status: Mapped[ActStatus] = mapped_column(
        Enum(ActStatus), nullable=False, default=ActStatus.IN_FORCE, index=True
    )
    pdf_url: Mapped[str] = mapped_column(String, nullable=False)
    html_url: Mapped[str] = mapped_column(String, nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    structured_content: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relationships
    versions: Mapped[list["ActVersion"]] = relationship(
        "ActVersion", back_populates="act", cascade="all, delete-orphan"
    )
    amendments_as_source: Mapped[list["Amendment"]] = relationship(
        "Amendment",
        foreign_keys="Amendment.source_act_id",
        back_populates="source_act",
        cascade="all, delete-orphan",
    )
    amendments_as_target: Mapped[list["Amendment"]] = relationship(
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

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    act_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("acts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_date: Mapped[date] = mapped_column(Date, nullable=False)
    changelog: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationship
    act: Mapped["Act"] = relationship("Act", back_populates="versions")

    __table_args__ = (
        Index("ix_act_versions_act_date", "act_id", "version_date"),
        UniqueConstraint("act_id", "version_date", name="uq_act_versions_act_date"),
    )

    def __repr__(self) -> str:
        return f"<ActVersion(act_id={self.act_id}, date={self.version_date})>"


class Amendment(Base):
    """Amendment relationship between two acts."""

    __tablename__ = "amendments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_act_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("acts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_act_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("acts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    amendment_type: Mapped[AmendmentType] = mapped_column(Enum(AmendmentType), nullable=False)
    source_article: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    target_article: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )

    # Relationships
    source_act: Mapped["Act"] = relationship(
        "Act", foreign_keys=[source_act_id], back_populates="amendments_as_source"
    )
    target_act: Mapped["Act"] = relationship(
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

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sync_type: Mapped[str] = mapped_column(String, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False)
    acts_processed: Mapped[int] = mapped_column(Integer, default=0)
    acts_created: Mapped[int] = mapped_column(Integer, default=0)
    acts_updated: Mapped[int] = mapped_column(Integer, default=0)
    acts_failed: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sync_metadata: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_sync_log_started", "started_at"),
        Index("ix_sync_log_status", "status"),
    )

    def __repr__(self) -> str:
        return f"<SyncLog(id={self.id}, type={self.sync_type}, status={self.status})>"