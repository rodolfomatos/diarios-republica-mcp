"""
Tests for database models and connection.
"""

from __future__ import annotations

import subprocess
from datetime import date

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from diarios_republica_mcp.db import get_database
from diarios_republica_mcp.db.models import (
    Act,
    ActStatus,
    ActType,
    ActVersion,
    Amendment,
    AmendmentType,
    Series,
    SyncLog,
)


def run_alembic_command(args: list[str]) -> None:
    """Run alembic command via subprocess."""
    result = subprocess.run(
        [".venv/bin/alembic"] + args,
        cwd="/opt/ai/diarios-republica-mcp",
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Alembic command failed: {result.stderr}")


def reset_database() -> None:
    """Drop all tables and re-run migrations via alembic subprocess."""
    run_alembic_command(["downgrade", "base"])
    run_alembic_command(["upgrade", "head"])


@pytest.fixture
async def db_session() -> AsyncSession:
    """Create a fresh database session for each test with migrations."""
    db = get_database()
    # Drop and recreate all tables via migrations (includes FTS5 triggers)
    reset_database()

    async with db.session() as session:
        yield session

    await db.close()


@pytest.fixture
async def db_session_no_commit() -> AsyncSession:
    """Create a session that rolls back on teardown (for tests that expect exceptions)."""
    db = get_database()
    reset_database()

    async with db.session_factory() as session:
        yield session
        await session.rollback()

    await db.close()


class TestActModel:
    """Tests for Act model."""

    @pytest.mark.asyncio
    async def test_create_act(self, db_session: AsyncSession) -> None:
        """Test creating an act."""
        act = Act(
            dre_id="123456789",
            eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
            number="12/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            date_entry_force=date(2024, 2, 1),
            title="Decreto-Lei n.º 12/2024",
            summary="Regime de trabalho remoto",
            pages_start=1,
            pages_end=10,
            signatories=[{"name": "Primeiro-Ministro", "role": "PM"}],
            keywords=["trabalho remoto", "direito laboral"],
            eurovoc_descriptors=["4216", "5231"],
            legal_basis=["Constituição, Art. 198"],
            status=ActStatus.IN_FORCE,
            pdf_url="https://dre.pt/dre/123456789/pdf",
            html_url="https://dre.pt/dre/123456789/html",
            raw_text="Texto completo do decreto-lei...",
        )
        db_session.add(act)
        await db_session.commit()
        await db_session.refresh(act)

        assert act.id is not None
        assert act.dre_id == "123456789"
        assert act.type == ActType.DECRETO_LEI
        assert act.series == Series.SERIE_I
        assert act.status == ActStatus.IN_FORCE

    @pytest.mark.asyncio
    async def test_act_unique_dre_id(self, db_session_no_commit: AsyncSession) -> None:
        """Test that dre_id is unique."""
        act1 = Act(
            dre_id="123456789",
            eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
            number="12/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            title="Act 1",
            pdf_url="https://dre.pt/pdf1",
            html_url="https://dre.pt/html1",
            raw_text="Text 1",
        )
        act2 = Act(
            dre_id="123456789",  # Same dre_id
            eli_uri="https://dre.pt/eli/dec-lei/13/2024/01/15/p/dre",
            number="13/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            title="Act 2",
            pdf_url="https://dre.pt/pdf2",
            html_url="https://dre.pt/html2",
            raw_text="Text 2",
        )
        db_session_no_commit.add(act1)
        await db_session_no_commit.commit()

        db_session_no_commit.add(act2)
        with pytest.raises(Exception):  # IntegrityError
            await db_session_no_commit.commit()

    @pytest.mark.asyncio
    async def test_act_unique_eli_uri(self, db_session_no_commit: AsyncSession) -> None:
        """Test that eli_uri is unique."""
        act1 = Act(
            dre_id="123456789",
            eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
            number="12/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            title="Act 1",
            pdf_url="https://dre.pt/pdf1",
            html_url="https://dre.pt/html1",
            raw_text="Text 1",
        )
        act2 = Act(
            dre_id="987654321",
            eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",  # Same eli_uri
            number="13/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            title="Act 2",
            pdf_url="https://dre.pt/pdf2",
            html_url="https://dre.pt/html2",
            raw_text="Text 2",
        )
        db_session_no_commit.add(act1)
        await db_session_no_commit.commit()

        db_session_no_commit.add(act2)
        with pytest.raises(Exception):  # IntegrityError
            await db_session_no_commit.commit()


class TestActVersionModel:
    """Tests for ActVersion model."""

    @pytest.mark.asyncio
    async def test_create_version(self, db_session: AsyncSession) -> None:
        """Test creating an act version."""
        act = Act(
            dre_id="123456789",
            eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
            number="12/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            title="Decreto-Lei n.º 12/2024",
            pdf_url="https://dre.pt/pdf",
            html_url="https://dre.pt/html",
            raw_text="Original text",
        )
        db_session.add(act)
        await db_session.commit()
        await db_session.refresh(act)

        version = ActVersion(
            act_id=act.id,
            version_date=date(2024, 3, 1),
            changelog="Alteração do artigo 5.º",
            raw_text="Updated text with article 5 changed",
        )
        db_session.add(version)
        await db_session.commit()
        await db_session.refresh(version)

        assert version.id is not None
        assert version.act_id == act.id
        assert version.version_date == date(2024, 3, 1)

    @pytest.mark.asyncio
    async def test_version_unique_per_act_date(self, db_session_no_commit: AsyncSession) -> None:
        """Test that version_date is unique per act."""
        act = Act(
            dre_id="123456789",
            eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
            number="12/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            title="Act",
            pdf_url="https://dre.pt/pdf",
            html_url="https://dre.pt/html",
            raw_text="Text",
        )
        db_session_no_commit.add(act)
        await db_session_no_commit.commit()
        await db_session_no_commit.refresh(act)

        v1 = ActVersion(
            act_id=act.id,
            version_date=date(2024, 3, 1),
            raw_text="Version 1",
        )
        v2 = ActVersion(
            act_id=act.id,
            version_date=date(2024, 3, 1),  # Same date
            raw_text="Version 2",
        )
        db_session_no_commit.add(v1)
        await db_session_no_commit.commit()

        db_session_no_commit.add(v2)
        with pytest.raises(Exception):  # IntegrityError
            await db_session_no_commit.commit()


class TestAmendmentModel:
    """Tests for Amendment model."""

    @pytest.mark.asyncio
    async def test_create_amendment(self, db_session: AsyncSession) -> None:
        """Test creating an amendment."""
        # Create source act (the amending act)
        source = Act(
            dre_id="111111111",
            eli_uri="https://dre.pt/eli/dec-lei/100/2024/01/15/p/dre",
            number="100/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            title="Decreto-Lei n.º 100/2024",
            pdf_url="https://dre.pt/pdf1",
            html_url="https://dre.pt/html1",
            raw_text="Altera o Decreto-Lei n.º 12/2024",
        )
        # Create target act (the amended act)
        target = Act(
            dre_id="222222222",
            eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
            number="12/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 1),
            title="Decreto-Lei n.º 12/2024",
            pdf_url="https://dre.pt/pdf2",
            html_url="https://dre.pt/html2",
            raw_text="Texto original",
        )
        db_session.add_all([source, target])
        await db_session.commit()
        await db_session.refresh(source)
        await db_session.refresh(target)

        amendment = Amendment(
            source_act_id=source.id,
            target_act_id=target.id,
            amendment_type=AmendmentType.ALTERA,
            source_article="Artigo 5.º",
            target_article="Artigo 5.º",
            description="Altera o regime de trabalho remoto",
        )
        db_session.add(amendment)
        await db_session.commit()
        await db_session.refresh(amendment)

        assert amendment.id is not None
        assert amendment.source_act_id == source.id
        assert amendment.target_act_id == target.id
        assert amendment.amendment_type == AmendmentType.ALTERA


class TestSyncLogModel:
    """Tests for SyncLog model."""

    @pytest.mark.asyncio
    async def test_create_sync_log(self, db_session: AsyncSession) -> None:
        """Test creating a sync log entry."""
        log = SyncLog(
            sync_type="daily",
            status="completed",
            acts_processed=100,
            acts_created=5,
            acts_updated=10,
            acts_failed=0,
            sync_metadata={"duration_seconds": 45.2},
        )
        db_session.add(log)
        await db_session.commit()
        await db_session.refresh(log)

        assert log.id is not None
        assert log.sync_type == "daily"
        assert log.status == "completed"
        assert log.acts_processed == 100


class TestFTS5:
    """Tests for FTS5 full-text search."""

    @pytest.mark.asyncio
    async def test_fts5_populated_on_insert(self, db_session: AsyncSession) -> None:
        """Test that FTS5 table is populated on act insert."""
        act = Act(
            dre_id="123456789",
            eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
            number="12/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            title="Decreto-Lei sobre trabalho remoto",
            summary="Regulamenta o regime de trabalho remoto",
            pdf_url="https://dre.pt/pdf",
            html_url="https://dre.pt/html",
            raw_text="Este decreto-lei estabelece o regime de trabalho remoto para funcionários públicos.",
        )
        db_session.add(act)
        await db_session.commit()

        # Query FTS5
        result = await db_session.execute(
            text("SELECT dre_id, title FROM acts_fts WHERE acts_fts MATCH 'trabalho remoto'")
        )
        rows = result.fetchall()

        assert len(rows) == 1
        assert rows[0].dre_id == "123456789"
        assert "trabalho remoto" in rows[0].title.lower()

    @pytest.mark.asyncio
    async def test_fts5_updated_on_update(self, db_session: AsyncSession) -> None:
        """Test that FTS5 is updated on act update."""
        act = Act(
            dre_id="123456789",
            eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
            number="12/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            title="Original Title",
            pdf_url="https://dre.pt/pdf",
            html_url="https://dre.pt/html",
            raw_text="Original text",
        )
        db_session.add(act)
        await db_session.commit()

        # Update act
        act.title = "Updated Title"
        act.raw_text = "Updated text with new content"
        await db_session.commit()

        # Query FTS5 for old title (should not match)
        result = await db_session.execute(
            text("SELECT title FROM acts_fts WHERE acts_fts MATCH 'Original'")
        )
        rows = result.fetchall()
        assert len(rows) == 0

        # Query FTS5 for new title (should match)
        result = await db_session.execute(
            text("SELECT title FROM acts_fts WHERE acts_fts MATCH 'Updated'")
        )
        rows = result.fetchall()
        assert len(rows) == 1
        assert rows[0].title == "Updated Title"

    @pytest.mark.asyncio
    async def test_fts5_deleted_on_delete(self, db_session: AsyncSession) -> None:
        """Test that FTS5 entry is removed on act delete."""
        act = Act(
            dre_id="123456789",
            eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
            number="12/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            title="Test Act",
            pdf_url="https://dre.pt/pdf",
            html_url="https://dre.pt/html",
            raw_text="Test text",
        )
        db_session.add(act)
        await db_session.commit()

        # Verify exists in FTS5
        result = await db_session.execute(
            text("SELECT COUNT(*) FROM acts_fts WHERE dre_id = '123456789'")
        )
        count = result.scalar()
        assert count == 1

        # Delete act
        await db_session.delete(act)
        await db_session.commit()

        # Verify removed from FTS5
        result = await db_session.execute(
            text("SELECT COUNT(*) FROM acts_fts WHERE dre_id = '123456789'")
        )
        count = result.scalar()
        assert count == 0


class TestDatabaseConnection:
    """Tests for database connection management."""

    @pytest.mark.asyncio
    async def test_get_database_singleton(self) -> None:
        """Test that get_database returns singleton."""
        db1 = get_database()
        db2 = get_database()
        assert db1 is db2

    @pytest.mark.asyncio
    async def test_session_context_manager(self) -> None:
        """Test session context manager commits on success."""
        db = get_database()
        await db.drop_all()
        await db.create_all()

        async with db.session() as session:
            act = Act(
                dre_id="123456789",
                eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
                number="12/2024",
                type=ActType.DECRETO_LEI,
                series=Series.SERIE_I,
                date_publication=date(2024, 1, 15),
                title="Test",
                pdf_url="https://dre.pt/pdf",
                html_url="https://dre.pt/html",
                raw_text="Text",
            )
            session.add(act)
        # Session should have committed

        # Verify in new session
        async with db.session() as session:
            result = await session.execute(
                select(Act).where(Act.dre_id == "123456789")
            )
            act = result.scalar_one_or_none()
            assert act is not None

        await db.close()

    @pytest.mark.asyncio
    async def test_session_rollback_on_error(self) -> None:
        """Test session rolls back on error."""
        db = get_database()
        await db.drop_all()
        await db.create_all()

        with pytest.raises(ValueError):
            async with db.session() as session:
                act = Act(
                    dre_id="123456789",
                    eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
                    number="12/2024",
                    type=ActType.DECRETO_LEI,
                    series=Series.SERIE_I,
                    date_publication=date(2024, 1, 15),
                    title="Test",
                    pdf_url="https://dre.pt/pdf",
                    html_url="https://dre.pt/html",
                    raw_text="Text",
                )
                session.add(act)
                raise ValueError("Test error")

        # Verify not committed
        async with db.session() as session:
            result = await session.execute(
                select(Act).where(Act.dre_id == "123456789")
            )
            act = result.scalar_one_or_none()
            assert act is None

        await db.close()


# Import text for raw SQL queries
