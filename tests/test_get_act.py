"""
Tests for get_act tool.
"""

from __future__ import annotations

from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from diarios_republica_mcp.tools import get_act
from diarios_republica_mcp.tools.get_act import GetActTool
from diarios_republica_mcp.tools.schemas import GetActRequest, SearchResultItem


class TestGetActTool:
    """Tests for GetActTool class."""

    @pytest.fixture
    def mock_session(self) -> MagicMock:
        """Create a mock async session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_resolve_identifier_eli_uri(self, mock_session: MagicMock) -> None:
        """Test ELI URI identification."""
        tool = GetActTool(session=mock_session)

        id_type, norm = tool._resolve_identifier("https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre")
        assert id_type == "eli_uri"
        assert norm == "https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre"

        id_type, norm = tool._resolve_identifier("http://dre.pt/eli/lei/1/2023/01/01/p/dre")
        assert id_type == "eli_uri"

    @pytest.mark.asyncio
    async def test_resolve_identifier_dre_id(self, mock_session: MagicMock) -> None:
        """Test DRE ID identification."""
        tool = GetActTool(session=mock_session)

        id_type, norm = tool._resolve_identifier("123456789")
        assert id_type == "dre_id"
        assert norm == "123456789"

    @pytest.mark.asyncio
    async def test_resolve_identifier_number(self, mock_session: MagicMock) -> None:
        """Test number format identification."""
        tool = GetActTool(session=mock_session)

        id_type, norm = tool._resolve_identifier("12/2024")
        assert id_type == "number"
        assert norm == "12/2024"

        id_type, norm = tool._resolve_identifier("1/2023")
        assert id_type == "number"
        assert norm == "1/2023"

    @pytest.mark.asyncio
    async def test_get_act_by_number(self, mock_session: MagicMock) -> None:
        """Test get_act by number."""
        from diarios_republica_mcp.db.models import Act, ActStatus, ActType, Series

        mock_act = Act(
            id=1,
            dre_id="123456789",
            eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
            number="12/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            title="Decreto-Lei n.º 12/2024",
            summary="Regime de trabalho remoto",
            status=ActStatus.IN_FORCE,
            pdf_url="https://dre.pt/pdf",
            html_url="https://dre.pt/html",
            raw_text="Full text...",
        )

        mock_session.execute = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_act]
        mock_session.execute.return_value = mock_result

        tool = GetActTool(session=mock_session)
        result = await tool.get_act(identifier="12/2024")

        assert isinstance(result, SearchResultItem)
        assert result.number == "12/2024"
        assert result.dre_id == "123456789"

    @pytest.mark.asyncio
    async def test_get_act_not_found(self, mock_session: MagicMock) -> None:
        """Test get_act raises ValueError for not found."""
        mock_session.execute = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_session.execute.return_value = mock_result

        tool = GetActTool(session=mock_session)

        with pytest.raises(ValueError, match="not found"):
            await tool.get_act(identifier="99/9999")

    @pytest.mark.asyncio
    async def test_get_act_ambiguous_returns_latest(self, mock_session: MagicMock) -> None:
        """Test get_act returns latest act for ambiguous number identifier (no version)."""
        from diarios_republica_mcp.db.models import Act, ActStatus, ActType, Series

        mock_act1 = Act(
            id=1,
            dre_id="111111111",
            eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
            number="12/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            title="Act 1",
            status=ActStatus.IN_FORCE,
            pdf_url="https://dre.pt/pdf1",
            html_url="https://dre.pt/html1",
            raw_text="Text 1",
        )
        mock_act2 = Act(
            id=2,
            dre_id="222222222",
            eli_uri="https://dre.pt/eli/lei/12/2024/01/15/p/dre",
            number="12/2024",
            type=ActType.LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 20),
            title="Act 2",
            status=ActStatus.IN_FORCE,
            pdf_url="https://dre.pt/pdf2",
            html_url="https://dre.pt/html2",
            raw_text="Text 2",
        )

        mock_session.execute = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_act1, mock_act2]
        mock_session.execute.return_value = mock_result

        tool = GetActTool(session=mock_session)

        # Should return the latest act (act2 has later date_publication)
        result = await tool.get_act(identifier="12/2024")
        assert isinstance(result, SearchResultItem)
        assert result.dre_id == "222222222"  # act2 is later


class TestGetActRequest:
    """Tests for GetActRequest schema."""

    def test_valid_request(self) -> None:
        """Test valid request creation."""
        request = GetActRequest(
            identifier="12/2024",
            version="2024-06-01",
        )
        assert request.identifier == "12/2024"
        assert request.version == "2024-06-01"

    def test_default_version(self) -> None:
        """Test default version is None."""
        request = GetActRequest(identifier="12/2024")
        assert request.version is None

    def test_version_latest(self) -> None:
        """Test version='latest' is accepted."""
        request = GetActRequest(identifier="12/2024", version="latest")
        assert request.version == "latest"

    def test_invalid_version_format(self) -> None:
        """Test invalid version format is rejected."""
        with pytest.raises(Exception):
            GetActRequest(identifier="12/2024", version="invalid")

    def test_invalid_date_format(self) -> None:
        """Test invalid date format is rejected."""
        with pytest.raises(Exception):
            GetActRequest(identifier="12/2024", version="01-06-2024")


class TestGetActIntegration:
    """Integration tests for get_act tool."""

    @pytest.mark.asyncio
    async def test_get_act_calls_tool(self) -> None:
        """Test get_act function calls the tool."""
        with patch("diarios_republica_mcp.tools.get_act.GetActTool") as mock_tool_class:
            mock_tool = AsyncMock()
            mock_tool_class.return_value.__aenter__.return_value = mock_tool

            mock_result = MagicMock()
            mock_result.model_dump_json.return_value = '{"dre_id": "123", "number": "12/2024"}'
            mock_tool.get_act.return_value = mock_result

            result = await get_act(identifier="12/2024", version=None)

            assert isinstance(result, MagicMock)
            mock_tool.get_act.assert_called_once_with(identifier="12/2024", version=None)

    @pytest.mark.asyncio
    async def test_get_act_error_handling(self) -> None:
        """Test get_act handles ValueError."""
        with patch("diarios_republica_mcp.tools.get_act.GetActTool") as mock_tool_class:
            mock_tool = AsyncMock()
            mock_tool_class.return_value.__aenter__.return_value = mock_tool
            mock_tool.get_act.side_effect = ValueError("Act not found: 99/9999")

            with pytest.raises(ValueError, match="not found"):
                await get_act(identifier="99/9999")


class TestGetActVersion:
    """Tests for get_act version parameter."""

    @pytest.fixture
    def mock_session(self) -> MagicMock:
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_get_act_with_version_latest(self, mock_session: MagicMock) -> None:
        """Test get_act with version='latest'."""
        from datetime import date

        from diarios_republica_mcp.db.models import Act, ActStatus, ActType, Series

        mock_act = Act(
            id=1,
            dre_id="123456789",
            eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
            number="12/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            title="Decreto-Lei n.º 12/2024",
            status=ActStatus.IN_FORCE,
            pdf_url="https://dre.pt/pdf",
            html_url="https://dre.pt/html",
            raw_text="Full text...",
        )

        mock_session.execute = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_act]
        mock_session.execute.return_value = mock_result

        tool = GetActTool(session=mock_session)
        result = await tool.get_act(identifier="12/2024", version="latest")

        assert isinstance(result, SearchResultItem)
        assert result.number == "12/2024"

    @pytest.mark.asyncio
    async def test_get_act_with_specific_version(self, mock_session: MagicMock) -> None:
        """Test get_act with specific version date."""
        from datetime import date

        from diarios_republica_mcp.db.models import (
            Act,
            ActStatus,
            ActType,
            ActVersion,
            Series,
        )

        mock_act = Act(
            id=1,
            dre_id="123456789",
            eli_uri="https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
            number="12/2024",
            type=ActType.DECRETO_LEI,
            series=Series.SERIE_I,
            date_publication=date(2024, 1, 15),
            title="Decreto-Lei n.º 12/2024",
            status=ActStatus.IN_FORCE,
            pdf_url="https://dre.pt/pdf",
            html_url="https://dre.pt/html",
            raw_text="Full text...",
        )
        mock_version = ActVersion(
            id=1,
            act_id=1,
            version_date=date(2024, 6, 1),
            changelog="Alteração do artigo 5.º",
            raw_text="Version text...",
        )
        mock_act.versions = [mock_version]

        mock_session.execute = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [mock_act]
        mock_session.execute.return_value = mock_result

        tool = GetActTool(session=mock_session)
        result = await tool.get_act(identifier="12/2024", version="2024-06-01")

        assert isinstance(result, SearchResultItem)
        assert result.number == "12/2024"

    @pytest.mark.asyncio
    async def test_get_act_invalid_version_format(self, mock_session: MagicMock) -> None:
        """Test get_act with invalid version format."""
        tool = GetActTool(session=mock_session)

        with pytest.raises(ValueError, match="Invalid version date format"):
            await tool.get_act(identifier="12/2024", version="invalid-date")
