"""
RSS/ATOM Feed Parser for Diários da República.

Parses the official dre.pt RSS/ATOM feed to discover newly published
legislation acts.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from urllib.parse import urljoin

import feedparser
import httpx

from diarios_republica_mcp.config import get_settings
from diarios_republica_mcp.ingestion.pdf_downloader import RateLimiter

logger = logging.getLogger(__name__)


@dataclass
class FeedActEntry:
    """Represents a single act entry from the feed."""

    dre_id: str | None
    eli_uri: str | None
    number: str | None
    title: str | None
    date_publication: date | None
    act_type: str | None
    series: str | None
    pdf_url: str | None
    html_url: str | None
    raw_entry: dict[str, Any]


class FeedParser:
    """Parses RSS/ATOM feeds from dre.pt."""

    def __init__(
        self,
        feed_url: str | None = None,
        rate_limiter: RateLimiter | None = None,
    ) -> None:
        settings = get_settings()
        self.feed_url = feed_url or settings.dre_rss_url
        # Allow passing a mock rate limiter for testing
        if rate_limiter is not None:
            self.rate_limiter = rate_limiter
        else:
            self.rate_limiter = RateLimiter(settings.dre_rate_limit_rps)
        self.timeout = settings.dre_request_timeout

        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(self.timeout),
            follow_redirects=True,
            limits=httpx.Limits(max_connections=1, max_keepalive_connections=1),
        )

    async def close(self) -> None:
        """Close HTTP client."""
        await self.client.aclose()

    async def __aenter__(self) -> FeedParser:
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.close()

    async def fetch_feed(self) -> feedparser.FeedParserDict:
        """
        Fetch and parse the RSS/ATOM feed.

        Returns parsed feed data from feedparser.
        """
        await self.rate_limiter.acquire()

        logger.info("fetching_feed", url=self.feed_url)

        response = await self.client.get(self.feed_url)
        response.raise_for_status()

        # Parse with feedparser
        feed = feedparser.parse(response.content)

        if feed.bozo:
            logger.warning("feed_parse_warning", bozo_exception=str(feed.bozo_exception))

        logger.info("feed_parsed", entries=len(feed.entries), feed_type=feed.version)

        return feed

    def parse_entries(self, feed: feedparser.FeedParserDict) -> list[FeedActEntry]:
        """
        Parse feed entries into FeedActEntry objects.

        Extracts act metadata from each feed entry.
        """
        entries = []

        for entry in feed.entries:
            try:
                parsed = self._parse_entry(entry)
                if parsed:
                    entries.append(parsed)
            except Exception as e:
                logger.warning("entry_parse_failed", error=str(e), entry_id=entry.get("id"))
                continue

        logger.info("entries_parsed", count=len(entries))
        return entries

    def _parse_entry(self, entry: dict[str, Any]) -> FeedActEntry | None:
        """Parse a single feed entry into FeedActEntry."""
        # Extract ELI URI - primary identifier
        eli_uri = self._extract_eli_uri(entry)
        if not eli_uri:
            logger.debug("no_eli_uri", entry_id=entry.get("id"))
            return None

        # Extract DRE ID from ELI URI or entry
        dre_id = self._extract_dre_id(entry, eli_uri)

        # Extract act number (e.g., "12/2024")
        number = self._extract_number(entry)

        # Extract title
        title = entry.get("title") or entry.get("title_detail", {}).get("value")

        # Extract publication date
        date_pub = self._parse_date(entry)

        # Extract act type and series from categories/tags
        act_type, series = self._extract_type_and_series(entry)

        # Extract PDF and HTML URLs
        pdf_url, html_url = self._extract_urls(entry)

        return FeedActEntry(
            dre_id=dre_id,
            eli_uri=eli_uri,
            number=number,
            title=title,
            date_publication=date_pub,
            act_type=act_type,
            series=series,
            pdf_url=pdf_url,
            html_url=html_url,
            raw_entry=entry,
        )

    def _extract_eli_uri(self, entry: dict[str, Any]) -> str | None:
        """Extract ELI URI from entry links or id."""
        # Check links for ELI URI
        for link in entry.get("links", []):
            href = link.get("href", "")
            if "eli" in href.lower() and "dre.pt" in href:
                return href

        # Check entry id
        entry_id = entry.get("id", "")
        if "eli" in entry_id.lower() and "dre.pt" in entry_id:
            return entry_id

        return None

    def _extract_dre_id(self, entry: dict[str, Any], eli_uri: str) -> str | None:
        """Extract DRE ID from entry or ELI URI."""
        import re

        # Try to extract from links (HTML link: https://dre.pt/dre/123456789/html)
        for link in entry.get("links", []):
            href = link.get("href", "")
            match = re.search(r"/dre/(\d{9})/", href)
            if match:
                return match.group(1)

        # Try to extract from ELI URI: https://dre.pt/eli/dec-lei/12/2024/01/15/p/dre
        match = re.search(r"/(\d{9})/", eli_uri)
        if match:
            return match.group(1)

        # Try entry id
        entry_id = entry.get("id", "")
        match = re.search(r"\b(\d{9})\b", entry_id)
        if match:
            return match.group(1)

        # Try DRE-specific fields
        for key in ["dre_id", "dre:identifier", "dc:identifier"]:
            if key in entry:
                val = entry[key]
                match = re.search(r"\b(\d{9})\b", str(val))
                if match:
                    return match.group(1)

        return None

    def _extract_number(self, entry: dict[str, Any]) -> str | None:
        """Extract act number (e.g., '12/2024')."""
        # Try title
        title = entry.get("title", "")
        import re
        match = re.search(r"\b(\d{1,3}/\d{4})\b", title)
        if match:
            return match.group(1)

        # Try summary/description
        summary = entry.get("summary", "") or entry.get("description", "")
        match = re.search(r"\b(\d{1,3}/\d{4})\b", summary)
        if match:
            return match.group(1)

        return None

    def _parse_date(self, entry: dict[str, Any]) -> date | None:
        """Parse publication date from entry."""
        # Try published_parsed
        if entry.get("published_parsed"):
            try:
                return date(*entry.published_parsed[:3])
            except (ValueError, TypeError):
                pass

        # Try updated_parsed
        if entry.get("updated_parsed"):
            try:
                return date(*entry.updated_parsed[:3])
            except (ValueError, TypeError):
                pass

        # Try published string
        if entry.get("published"):
            try:
                return datetime.fromisoformat(entry.published.replace("Z", "+00:00")).date()
            except (ValueError, AttributeError):
                pass

        # Try published_parsed (dict with key)
        if entry.get("published_parsed"):
            try:
                pp = entry.published_parsed
                if isinstance(pp, dict):
                    return date(pp.get("year", 2024), pp.get("month", 1), pp.get("day", 1))
                else:
                    return date(*pp[:3])
            except (ValueError, AttributeError, TypeError):
                pass

        return None

    def _extract_type_and_series(
        self, entry: dict[str, Any]
    ) -> tuple[str | None, str | None]:
        """Extract act type and series from categories/tags."""
        act_type = None
        series = None

        # Check tags (feedparser puts RSS categories in tags)
        for tag in entry.get("tags", []):
            term = tag.get("term", "").lower()
            if any(
                kw in term
                for kw in [
                    "decreto-lei",
                    "lei",
                    "portaria",
                    "despacho",
                    "decreto regulamentar",
                    "declaração",
                    "resolução",
                    "regulamento",
                ]
            ):
                act_type = term.upper().replace(" ", "_").replace("-", "_")

            if "série ii" in term or "serie ii" in term:
                series = "SERIE_II"
            elif "série i" in term or "serie i" in term:
                series = "SERIE_I"

        # Also check categories field (some feeds use this)
        if not series:
            for cat in entry.get("categories", []):
                term = str(cat).lower()
                if "série i" in term or "serie i" in term:
                    series = "SERIE_I"
                elif "série ii" in term or "serie ii" in term:
                    series = "SERIE_II"

        # Fallback: infer from title
        if not act_type:
            title = (entry.get("title") or "").lower()
            if "decreto-lei" in title:
                act_type = "DECRETO_LEI"
            elif "lei n" in title:
                act_type = "LEI"
            elif "portaria" in title:
                act_type = "PORTARIA"
            elif "despacho" in title:
                act_type = "DESPACHO"
            elif "decreto regulamentar" in title:
                act_type = "DECRETO_REGULAMENTAR"

        return act_type, series

    def _extract_urls(self, entry: dict[str, Any]) -> tuple[str | None, str | None]:
        """Extract PDF and HTML URLs from entry links."""
        pdf_url = None
        html_url = None

        for link in entry.get("links", []):
            href = link.get("href", "")
            link_type = link.get("type", "").lower()

            if "pdf" in link_type or href.endswith(".pdf"):
                pdf_url = href
            elif "html" in link_type or href.endswith(".html") or href.endswith(".htm") or not html_url and "dre.pt" in href:
                html_url = href

        return pdf_url, html_url

    async def fetch_all_pages(self) -> list[FeedActEntry]:
        """
        Fetch and parse all pages of the feed.

        Handles pagination if feed has multiple pages.
        """
        all_entries = []
        current_url = self.feed_url

        while current_url:
            await self.rate_limiter.acquire()

            logger.info("fetching_feed_page", url=current_url)

            response = await self.client.get(current_url)
            response.raise_for_status()

            feed = feedparser.parse(response.content)

            if feed.bozo:
                bozo_msg = str(feed.bozo_exception) if feed.bozo_exception else "unknown"
                logger.warning("feed_parse_warning: %s", bozo_msg)

            entries = self.parse_entries(feed)
            all_entries.extend(entries)

            logger.info("page_parsed", entries=len(entries), total=len(all_entries))

            # Find next page link
            next_url = None
            for link in feed.feed.get("links", []):
                if link.get("rel") == "next":
                    next_url = link.get("href")
                    break

            current_url = urljoin(current_url, next_url) if next_url else None

        logger.info("all_pages_fetched", total_entries=len(all_entries))
        return all_entries


async def fetch_dre_feed(
    feed_url: str | None = None,
) -> list[FeedActEntry]:
    """Convenience function to fetch and parse DRE feed."""
    async with FeedParser(feed_url=feed_url) as parser:
        return await parser.fetch_all_pages()
