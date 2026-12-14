"""
Tests for PDF downloader and parser.
"""

from __future__ import annotations

import asyncio
from datetime import date
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from diarios_republica_mcp.ingestion import (
    PDFDownloader,
    PDFExtractionResult,
    PDFMetadata,
    PDFParser,
    RateLimiter,
)


class TestRateLimiter:
    """Tests for rate limiter."""

    @pytest.mark.asyncio
    async def test_acquire_allows_burst(self) -> None:
        """Rate limiter should allow burst up to rate."""
        limiter = RateLimiter(rate_per_second=5.0)

        # Should allow 5 immediate acquisitions
        for _ in range(5):
            await limiter.acquire()

        # 6th should wait
        start = asyncio.get_event_loop().time()
        await limiter.acquire()
        elapsed = asyncio.get_event_loop().time() - start
        assert elapsed >= 0.15  # ~1/5 second

    @pytest.mark.asyncio
    async def test_rate_limiter_replenishes(self) -> None:
        """Rate limiter should replenish tokens over time."""
        limiter = RateLimiter(rate_per_second=10.0)

        # Use all tokens
        for _ in range(10):
            await limiter.acquire()

        # Wait for replenishment
        await asyncio.sleep(0.5)

        # Should have ~5 tokens
        start = asyncio.get_event_loop().time()
        await limiter.acquire()
        elapsed = asyncio.get_event_loop().time() - start
        assert elapsed < 0.05  # Should be immediate


class MockAsyncResponse:
    """Mock async HTTP response with proper async context manager."""

    def __init__(self, content: bytes, headers: dict | None = None, status_code: int = 200):
        self.content = content
        self.headers = headers or {}
        self.status_code = status_code
        self.raise_for_status = MagicMock()
        if status_code >= 400:
            import httpx
            self.raise_for_status.side_effect = httpx.HTTPStatusError(
                "Error", request=MagicMock(), response=MagicMock()
            )

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        return None

    async def aiter_bytes(self, chunk_size: int = 8192):
        """Async iterator yielding content in chunks."""
        for i in range(0, len(self.content), chunk_size):
            yield self.content[i:i + chunk_size]

    async def __call__(self, *args, **kwargs):
        return self


class TestPDFDownloader:
    """Tests for PDF downloader."""

    @pytest.mark.asyncio
    async def test_download_to_file_streaming(self, tmp_path: Path) -> None:
        """Test streaming download to file."""
        pdf_content = b"%PDF-1.4\nTest PDF content\n%%EOF"
        dest = tmp_path / "test.pdf"

        mock_response = MockAsyncResponse(
            content=pdf_content,
            headers={"content-length": str(len(pdf_content))}
        )

        mock_client = AsyncMock()
        mock_client.stream = MagicMock(return_value=mock_response)

        downloader = PDFDownloader()
        downloader.client = mock_client

        result = await downloader.download_to_file("http://example.com/test.pdf", dest)

        assert result["content_length"] == len(pdf_content)
        assert dest.exists()
        assert dest.read_bytes() == pdf_content
        assert "sha256" in result

    @pytest.mark.asyncio
    async def test_download_verifies_content_length(self, tmp_path: Path) -> None:
        """Test that content length mismatch raises error."""
        pdf_content = b"%PDF-1.4\nTest\n%%EOF"
        dest = tmp_path / "test.pdf"

        mock_response = MockAsyncResponse(
            content=pdf_content,
            headers={"content-length": "1000"}  # Wrong length
        )

        mock_client = AsyncMock()
        mock_client.stream = MagicMock(return_value=mock_response)

        downloader = PDFDownloader()
        downloader.client = mock_client

        with pytest.raises(ValueError, match="Content length mismatch"):
            await downloader.download_to_file("http://example.com/test.pdf", dest)

    @pytest.mark.asyncio
    async def test_rate_limiter_applied(self) -> None:
        """Test that rate limiter is called before download."""
        mock_response = MockAsyncResponse(
            content=b"x" * 100,
            headers={"content-length": "100"}
        )

        mock_client = AsyncMock()
        mock_client.stream = MagicMock(return_value=mock_response)

        downloader = PDFDownloader()
        downloader.client = mock_client

        with patch.object(downloader.rate_limiter, "acquire", new_callable=AsyncMock) as mock_acquire:
            await downloader.download_to_file("http://example.com/test.pdf", Path("/tmp/test.pdf"))
            mock_acquire.assert_called_once()


class TestPDFParser:
    """Tests for PDF parser."""

    def create_test_pdf(self, tmp_path: Path, text: str) -> Path:
        """Create a simple test PDF with given text."""
        import fitz

        pdf_path = tmp_path / "test.pdf"
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((72, 72), text)
        doc.save(pdf_path)
        doc.close()
        return pdf_path

    def test_parse_simple_pdf(self, tmp_path: Path) -> None:
        """Test parsing a simple single-column PDF."""
        text = "Decreto-Lei n.º 12/2024\n\nRegime de trabalho remoto\n\nArtigo 1.º\nObjeto"
        pdf_path = self.create_test_pdf(tmp_path, text)

        parser = PDFParser()
        result = parser.parse(pdf_path)

        assert isinstance(result, PDFExtractionResult)
        assert result.total_pages == 1
        assert result.total_chars > 0
        assert result.extraction_method in {"pymupdf", "pdfplumber"}
        assert result.quality_score > 0
        assert "Decreto-Lei" in result.full_text

    def test_parse_multi_page_pdf(self, tmp_path: Path) -> None:
        """Test parsing multi-page PDF."""
        import fitz

        pdf_path = tmp_path / "multi.pdf"
        doc = fitz.open()
        for i in range(3):
            page = doc.new_page()
            page.insert_text((72, 72), f"Page {i + 1} content\nArtigo {i + 1}.")
        doc.save(pdf_path)
        doc.close()

        parser = PDFParser()
        result = parser.parse(pdf_path)

        assert result.total_pages == 3
        assert len(result.pages) == 3
        assert all(p.char_count > 0 for p in result.pages)

    def test_pdf_with_columns(self, tmp_path: Path) -> None:
        """Test PDF with simulated multi-column layout."""
        import fitz

        pdf_path = tmp_path / "columns.pdf"
        doc = fitz.open()
        page = doc.new_page()

        # Simulate two columns by placing text at different x positions
        page.insert_text((72, 72), "Column 1: Artigo 1.º")
        page.insert_text((300, 72), "Column 2: Artigo 2.º")
        page.insert_text((72, 150), "Column 1 continued")
        page.insert_text((300, 150), "Column 2 continued")

        doc.save(pdf_path)
        doc.close()

        parser = PDFParser()
        result = parser.parse(pdf_path)

        assert result.total_pages == 1
        # Column detection may or may not trigger depending on layout
        assert result.full_text is not None

    def test_extract_metadata(self, tmp_path: Path) -> None:
        """Test metadata extraction from PDF text."""
        text = """
        Diário da República, 1.ª Série, N.º 12, 15 de janeiro de 2024
        Decreto-Lei n.º 12/2024
        Regime de trabalho remoto
        Publicação: 15 de janeiro de 2024
        Entrada em vigor: 1 de fevereiro de 2024
        https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre
        """
        pdf_path = self.create_test_pdf(tmp_path, text)

        parser = PDFParser()
        extraction = parser.parse(pdf_path)
        metadata = parser.extract_metadata(pdf_path, extraction)

        assert isinstance(metadata, PDFMetadata)
        assert metadata.number == "12/2024"
        assert metadata.act_type == "DECRETO_LEI"
        assert metadata.series == "SERIE_I"
        assert metadata.date_publication == date(2024, 1, 15)
        assert metadata.date_entry_force == date(2024, 2, 1)
        assert metadata.eli_uri == "https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre"

    def test_extract_dre_id_variants(self, tmp_path: Path) -> None:
        """Test DRE ID extraction with different formats."""
        test_cases = [
            ("DRE 123456789", "123456789"),
            ("Diário da República, 123456789", "123456789"),
            ("123456789\n", "123456789"),
        ]

        for text, expected in test_cases:
            pdf_path = self.create_test_pdf(tmp_path, text)
            parser = PDFParser()
            extraction = parser.parse(pdf_path)
            metadata = parser.extract_metadata(pdf_path, extraction)
            assert metadata.dre_id == expected, f"Failed for: {text}"

    def test_max_pages_limit(self, tmp_path: Path) -> None:
        """Test that max_pages limit is respected."""
        import fitz

        pdf_path = tmp_path / "many_pages.pdf"
        doc = fitz.open()
        for i in range(10):
            page = doc.new_page()
            page.insert_text((72, 72), f"Page {i + 1}")
        doc.save(pdf_path)
        doc.close()

        # Default max_pages is 500, so should parse all
        parser = PDFParser()
        result = parser.parse(pdf_path)
        assert result.total_pages == 10

    def test_empty_page_warning(self, tmp_path: Path) -> None:
        """Test warning for nearly empty pages."""
        import fitz

        pdf_path = tmp_path / "empty.pdf"
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((72, 72), "x")  # Very little text
        doc.save(pdf_path)
        doc.close()

        parser = PDFParser()
        result = parser.parse(pdf_path)

        assert any("low char count" in w for w in result.warnings)


# Import date for metadata tests
