"""
PDF Downloader for Diários da República.

Handles HTTP downloads with rate limiting, retries, and streaming.
"""

from __future__ import annotations

import asyncio
import hashlib
import tempfile
from pathlib import Path

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from diarios_republica_mcp.config import get_settings


class RateLimiter:
    """Token bucket rate limiter for HTTP requests."""

    def __init__(self, rate_per_second: float) -> None:
        self.rate = rate_per_second
        self.tokens = rate_per_second
        self.last_update = asyncio.get_event_loop().time()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Acquire a token, waiting if necessary."""
        async with self._lock:
            now = asyncio.get_event_loop().time()
            elapsed = now - self.last_update
            self.tokens = min(self.rate, self.tokens + elapsed * self.rate)
            self.last_update = now

            if self.tokens >= 1:
                self.tokens -= 1
                return

            # Wait for token
            wait_time = (1 - self.tokens) / self.rate
            self.tokens = 0
            await asyncio.sleep(wait_time)


class PDFDownloader:
    """Downloads PDFs from DRE with rate limiting and retries."""

    def __init__(self, rate_limiter: RateLimiter | None = None) -> None:
        settings = get_settings()
        self.rate_limiter = rate_limiter or RateLimiter(settings.dre_rate_limit_rps)
        self.timeout = settings.dre_request_timeout
        self.max_retries = settings.dre_max_retries

        # Configure HTTP client
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(self.timeout),
            follow_redirects=True,
            limits=httpx.Limits(max_connections=1, max_keepalive_connections=1),
        )

    async def close(self) -> None:
        """Close HTTP client."""
        await self.client.aclose()

    async def __aenter__(self) -> PDFDownloader:
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.close()

    @retry(
        wait=wait_exponential_jitter(initial=1, max=30),
        stop=stop_after_attempt(3),
        retry=retry_if_exception_type(
            (httpx.TimeoutException, httpx.NetworkError, httpx.HTTPStatusError)
        ),
    )
    async def download_to_file(self, url: str, dest_path: Path) -> dict:
        """
        Download PDF to file with streaming.

        Returns metadata dict with: content_length, sha256, file_path
        """
        await self.rate_limiter.acquire()

        # Stream download to avoid memory issues with large PDFs
        async with self.client.stream("GET", url) as response:
            response.raise_for_status()

            content_length = response.headers.get("content-length")
            if content_length:
                content_length = int(content_length)

            sha256 = hashlib.sha256()
            total_bytes = 0

            with open(dest_path, "wb") as f:
                async for chunk in response.aiter_bytes(chunk_size=8192):
                    f.write(chunk)
                    sha256.update(chunk)
                    total_bytes += len(chunk)

            # Verify content length matches
            if content_length and total_bytes != content_length:
                raise ValueError(
                    f"Content length mismatch: expected {content_length}, got {total_bytes}"
                )

            return {
                "url": url,
                "file_path": str(dest_path),
                "content_length": total_bytes,
                "sha256": sha256.hexdigest(),
                "downloaded_at": asyncio.get_event_loop().time(),
            }

    async def download_to_bytes(self, url: str) -> bytes:
        """Download PDF to bytes (for small PDFs only)."""
        await self.rate_limiter.acquire()

        response = await self.client.get(url)
        response.raise_for_status()
        return response.content


def create_temp_pdf_file() -> tuple[Path, tempfile._TemporaryFileWrapper]:
    """Create a temporary file for PDF download."""
    tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
    return Path(tmp.name), tmp


async def download_pdf_to_temp(url: str, downloader: PDFDownloader) -> Path:
    """Convenience function: download PDF to temp file."""
    temp_path, _ = create_temp_pdf_file()
    try:
        await downloader.download_to_file(url, temp_path)
        return temp_path
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise
