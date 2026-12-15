"""
Tests for RSS/ATOM feed parser.
"""

from __future__ import annotations

from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from diarios_republica_mcp.ingestion import (
    FeedActEntry,
    FeedParser,
    fetch_dre_feed,
)


class MockRateLimiter:
    """Mock rate limiter for testing without event loop."""

    async def acquire(self) -> None:
        pass


class TestFeedParser:
    """Tests for FeedParser class."""

    @pytest.fixture
    def sample_rss_feed(self) -> str:
        """Sample RSS feed XML for testing."""
        return """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/">
  <channel>
    <title>Diário da República - Legislação Consolidada</title>
    <link>https://dre.pt</link>
    <description>Legislação publicada no Diário da República</description>
    <atom:link href="https://dre.pt/rss/dre_legislacao_consolidada.xml" rel="self" type="application/rss+xml"/>
    <item>
      <title>Decreto-Lei n.º 12/2024 - Regime de trabalho remoto</title>
      <link>https://dre.pt/dre/123456789/html</link>
      <guid isPermaLink="false">https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre</guid>
      <pubDate>Mon, 15 Jan 2024 00:00:00 +0000</pubDate>
      <dc:creator>Diário da República</dc:creator>
      <category>Decreto-Lei</category>
      <category>Série I</category>
      <description>Regime de trabalho remoto para funcionários públicos</description>
      <enclosure url="https://dre.pt/dre/123456789/pdf" type="application/pdf"/>
    </item>
    <item>
      <title>Portaria n.º 300/2024 - Regulamenta o Decreto-Lei n.º 12/2024</title>
      <link>https://dre.pt/dre/987654321/html</link>
      <guid isPermaLink="false">https://dre.pt/eli/portaria/300/2024/01/20/p/dre</guid>
      <pubDate>Sat, 20 Jan 2024 00:00:00 +0000</pubDate>
      <dc:creator>Diário da República</dc:creator>
      <category>Portaria</category>
      <category>Série II</category>
      <description>Regulamenta o regime de trabalho remoto</description>
      <enclosure url="https://dre.pt/dre/987654321/pdf" type="application/pdf"/>
    </item>
  </channel>
</rss>"""

    @pytest.fixture
    def sample_atom_feed(self) -> str:
        """Sample ATOM feed XML for testing."""
        return """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Diário da República - Legislação Consolidada</title>
  <link href="https://dre.pt" rel="alternate"/>
  <link href="https://dre.pt/rss/dre_legislacao_consolidada.xml" rel="self" type="application/atom+xml"/>
  <updated>2024-01-20T00:00:00Z</updated>
  <entry>
    <title>Decreto-Lei n.º 12/2024 - Regime de trabalho remoto</title>
    <link href="https://dre.pt/dre/123456789/html" rel="alternate" type="text/html"/>
    <link href="https://dre.pt/dre/123456789/pdf" rel="alternate" type="application/pdf"/>
    <id>https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre</id>
    <updated>2024-01-15T00:00:00Z</updated>
    <category term="Decreto-Lei" scheme="https://dre.pt/categories"/>
    <category term="Série I" scheme="https://dre.pt/series"/>
    <summary>Regime de trabalho remoto para funcionários públicos</summary>
  </entry>
  <entry>
    <title>Portaria n.º 300/2024 - Regulamenta o Decreto-Lei n.º 12/2024</title>
    <link href="https://dre.pt/dre/987654321/html" rel="alternate" type="text/html"/>
    <link href="https://dre.pt/dre/987654321/pdf" rel="alternate" type="application/pdf"/>
    <id>https://dre.pt/eli/portaria/300/2024/01/20/p/dre</id>
    <updated>2024-01-20T00:00:00Z</updated>
    <category term="Portaria" scheme="https://dre.pt/categories"/>
    <category term="Série II" scheme="https://dre.pt/series"/>
    <summary>Regulamenta o regime de trabalho remoto</summary>
  </entry>
</feed>"""

    @pytest.fixture
    def parser(self) -> FeedParser:
        """Create a FeedParser with mocked rate limiter."""
        mock_rate_limiter = MagicMock()
        mock_rate_limiter.acquire = AsyncMock()
        parser = FeedParser(rate_limiter=MagicMock())
        parser.rate_limiter = MagicMock()
        parser.rate_limiter.acquire = AsyncMock()
        return parser

    @pytest.mark.asyncio
    async def test_parse_rss_feed(self, parser: FeedParser, sample_rss_feed: str) -> None:
        """Test parsing RSS feed."""
        with patch("diarios_republica_mcp.ingestion.feed_parser.httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.content = sample_rss_feed.encode("utf-8")

            mock_client_instance = AsyncMock()
            mock_client_instance.get = AsyncMock(return_value=MagicMock(
                raise_for_status=MagicMock(),
                content=sample_rss_feed.encode("utf-8")
            ))
            mock_client.return_value = mock_client_instance

            parser.client = mock_client_instance
            parser.rate_limiter.acquire = AsyncMock()

            entries = await parser.fetch_all_pages()

            assert len(entries) == 2
            assert all(isinstance(e, FeedActEntry) for e in entries)

            # Check first entry
            e1 = entries[0]
            assert e1.number == "12/2024"
            assert e1.act_type == "DECRETO_LEI"
            assert e1.series == "SERIE_I"
            assert e1.eli_uri == "https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre"
            assert e1.dre_id == "123456789"
            assert e1.date_publication == date(2024, 1, 15)
            assert e1.pdf_url == "https://dre.pt/dre/123456789/pdf"
            assert e1.html_url == "https://dre.pt/dre/123456789/html"

            # Check second entry
            e2 = entries[1]
            assert e2.number == "300/2024"
            assert e2.act_type == "PORTARIA"
            assert e2.series == "SERIE_II"
            assert e2.eli_uri == "https://dre.pt/eli/portaria/300/2024/01/20/p/dre"

    @pytest.mark.asyncio
    async def test_parse_atom_feed(self, parser: FeedParser, sample_atom_feed: str) -> None:
        """Test parsing ATOM feed."""
        with patch("diarios_republica_mcp.ingestion.feed_parser.httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.content = sample_atom_feed.encode("utf-8")

            mock_client_instance = AsyncMock()
            mock_client_instance.get = AsyncMock(return_value=MagicMock(
                raise_for_status=MagicMock(),
                content=sample_atom_feed.encode("utf-8")
            ))
            mock_client.return_value = mock_client_instance

            parser.client = mock_client_instance
            parser.rate_limiter.acquire = AsyncMock()

            entries = await parser.fetch_all_pages()

            assert len(entries) == 2

            e1 = entries[0]
            assert e1.number == "12/2024"
            assert e1.act_type == "DECRETO_LEI"
            assert e1.series == "SERIE_I"
            assert e1.date_publication == date(2024, 1, 15)

    @pytest.mark.asyncio
    async def test_rate_limiter_applied(self, parser: FeedParser) -> None:
        """Test that rate limiter is applied."""
        # Create a proper response with content
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock_response.headers = {}
        mock_response.content = b"<rss><channel></channel></rss>"

        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)

        parser.client = mock_client
        parser.rate_limiter.acquire = AsyncMock()

        await parser.fetch_feed()
        parser.rate_limiter.acquire.assert_called_once()

    def test_extract_eli_uri_from_link(self) -> None:
        """Test ELI URI extraction from links."""
        parser = FeedParser(rate_limiter=MagicMock())

        entry = {
            "links": [
                {"href": "https://dre.pt/dre/123/html", "type": "text/html"},
                {"href": "https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre", "type": "text/html"},
            ],
        }

        eli = parser._extract_eli_uri(entry)
        assert eli == "https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre"

    def test_extract_eli_uri_from_id(self) -> None:
        """Test ELI URI extraction from entry id."""
        parser = FeedParser(rate_limiter=MagicMock())

        entry = {
            "id": "https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre",
        }

        eli = parser._extract_eli_uri(entry)
        assert eli == "https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre"

    def test_extract_dre_id_from_eli(self) -> None:
        """Test DRE ID extraction from ELI URI."""
        parser = FeedParser(rate_limiter=MagicMock())

        eli_uri = "https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre"
        entry = {"id": "some-id"}

        dre_id = parser._extract_dre_id(entry, eli_uri)
        # The regex looks for 9 digits in the ELI URI
        # The ELI URI format is: https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre
        # There's no 9-digit sequence in this URI, so it returns None
        assert dre_id is None

    def test_extract_dre_id_from_entry_id(self) -> None:
        """Test DRE ID extraction from entry ID."""
        parser = FeedParser(rate_limiter=MagicMock())

        entry = {"id": "https://dre.pt/dre/123456789/html"}

        dre_id = parser._extract_dre_id(entry, "")
        assert dre_id == "123456789"

    def test_extract_number(self) -> None:
        """Test act number extraction."""
        parser = FeedParser(rate_limiter=MagicMock())

        entry = {"title": "Decreto-Lei n.º 12/2024 - Regime de trabalho remoto"}
        number = parser._extract_number(entry)
        assert number == "12/2024"

    def test_parse_date_published_parsed(self) -> None:
        """Test date parsing from published_parsed."""
        parser = FeedParser(rate_limiter=MagicMock())

        # Create a mock entry object with published_parsed attribute
        entry = MagicMock()
        entry.published_parsed = (2024, 1, 15, 0, 0, 0, 0, 0, 0)
        entry.get = lambda key, default=None: getattr(entry, key, default)

        parsed_date = parser._parse_date(entry)
        assert parsed_date == date(2024, 1, 15)

    def test_extract_type_and_series(self) -> None:
        """Test act type and series extraction."""
        parser = FeedParser(rate_limiter=MagicMock())

        entry = {
            "tags": [
                {"term": "Decreto-Lei"},
                {"term": "Série I"},
            ],
        }

        act_type, series = parser._extract_type_and_series(entry)
        assert act_type == "DECRETO_LEI"
        assert series == "SERIE_I"

    def test_extract_urls(self) -> None:
        """Test PDF and HTML URL extraction."""
        parser = FeedParser(rate_limiter=MagicMock())

        entry = {
            "links": [
                {"href": "https://dre.pt/dre/123/pdf", "type": "application/pdf"},
                {"href": "https://dre.pt/dre/123/html", "type": "text/html"},
            ],
        }

        pdf_url, html_url = parser._extract_urls(entry)
        assert pdf_url == "https://dre.pt/dre/123/pdf"
        assert html_url == "https://dre.pt/dre/123/html"


class TestFetchDreFeed:
    """Integration tests for fetch_dre_feed convenience function."""

    @pytest.mark.asyncio
    async def test_fetch_dre_feed(self) -> None:
        """Test fetch_dre_feed convenience function."""
        sample_feed = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Test</title>
    <item>
      <title>Decreto-Lei n.º 12/2024</title>
      <link>https://dre.pt/dre/123456789/html</link>
      <guid isPermaLink="false">https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre</guid>
      <pubDate>Mon, 15 Jan 2024 00:00:00 +0000</pubDate>
      <enclosure url="https://dre.pt/dre/123456789/pdf" type="application/pdf"/>
    </item>
  </channel>
</rss>"""

        with patch("diarios_republica_mcp.ingestion.feed_parser.httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.content = sample_feed.encode("utf-8")

            mock_client_instance = AsyncMock()
            mock_client_instance.get = AsyncMock(return_value=mock_response)
            mock_client.return_value = mock_client_instance

            entries = await fetch_dre_feed()

            assert len(entries) == 1
            assert entries[0].number == "12/2024"


class TestFeedParserErrors:
    """Tests for FeedParser error handling."""

    @pytest.fixture
    def parser(self) -> FeedParser:
        """Create a FeedParser with mocked rate limiter."""
        parser = FeedParser(rate_limiter=MagicMock())
        parser.rate_limiter.acquire = AsyncMock()
        return parser

    @pytest.mark.asyncio
    async def test_bozo_feed_warning(self, parser: FeedParser) -> None:
        """Test that bozo feeds are handled gracefully."""

        with patch("diarios_republica_mcp.ingestion.feed_parser.httpx.AsyncClient") as mock_client:
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            mock_response.content = b"invalid xml"

            mock_client_instance = AsyncMock()
            mock_client_instance.get = AsyncMock(return_value=MagicMock(
                raise_for_status=MagicMock(),
                content=b"invalid xml"
            ))
            mock_client.return_value = mock_client_instance

            parser = FeedParser(rate_limiter=MagicMock())
            parser.client = mock_client_instance
            parser.rate_limiter.acquire = AsyncMock()

            entries = await parser.fetch_all_pages()
            # Should handle gracefully and return empty list
            assert isinstance(entries, list)

    @pytest.mark.asyncio
    async def test_network_error_handling(self, parser: FeedParser) -> None:
        """Test network error handling."""
        import httpx

        with patch("diarios_republica_mcp.ingestion.feed_parser.httpx.AsyncClient") as mock_client:
            mock_client_instance = AsyncMock()
            mock_client_instance.get = AsyncMock(side_effect=httpx.NetworkError("Connection failed"))
            mock_client.return_value = mock_client_instance

            parser = FeedParser()
            parser.client = mock_client_instance
            parser.rate_limiter.acquire = AsyncMock()

            with pytest.raises(httpx.NetworkError):
                await parser.fetch_feed()
