"""
Ingestion module for Diários da República MCP.

Handles PDF download, parsing, and metadata extraction.
"""

from __future__ import annotations

from diarios_republica_mcp.ingestion.feed_parser import (
    FeedActEntry,
    FeedParser,
    fetch_dre_feed,
)
from diarios_republica_mcp.ingestion.pdf_downloader import (
    PDFDownloader,
    RateLimiter,
    create_temp_pdf_file,
    download_pdf_to_temp,
)
from diarios_republica_mcp.ingestion.pdf_parser import (
    PageText,
    PDFExtractionResult,
    PDFMetadata,
    PDFParser,
)

__all__ = [
    "FeedActEntry",
    "FeedParser",
    "fetch_dre_feed",
    "PDFDownloader",
    "RateLimiter",
    "create_temp_pdf_file",
    "download_pdf_to_temp",
    "PDFParser",
    "PDFExtractionResult",
    "PDFMetadata",
    "PageText",
]
