"""
PDF Parser for Diários da República.

Extracts text and metadata from PDFs using pymupdf (primary) + pdfplumber (fallback).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import fitz  # pymupdf
import pdfplumber

from diarios_republica_mcp.config import get_settings


@dataclass
class PageText:
    """Text content of a single PDF page."""

    page_number: int
    text: str
    char_count: int
    has_columns: bool
    column_boundaries: list[float]


@dataclass
class PDFExtractionResult:
    """Result of PDF text extraction."""

    full_text: str
    pages: list[PageText]
    total_pages: int
    total_chars: int
    avg_chars_per_page: float
    extraction_method: str  # "pymupdf" or "pdfplumber"
    quality_score: float  # 0.0 - 1.0
    warnings: list[str]


@dataclass
class PDFMetadata:
    """Metadata extracted from PDF."""

    dre_id: str | None
    eli_uri: str | None
    number: str | None
    title: str | None
    date_publication: date | None
    date_entry_force: date | None
    pages_start: int | None
    pages_end: int | None
    act_type: str | None
    series: str | None
    signatories: list[dict]
    keywords: list[str]
    eurovoc_descriptors: list[str]
    legal_basis: list[str]


class PDFParser:
    """Parses PDFs with pymupdf (primary) and pdfplumber (fallback)."""

    def __init__(self) -> None:
        settings = get_settings()
        self.max_pages = settings.pdf_max_pages

    def parse(self, pdf_path: Path) -> PDFExtractionResult:
        """
        Parse PDF with pymupdf (primary), fallback to pdfplumber.

        Returns structured extraction result with quality metrics.
        """
        # Try pymupdf first (better for multi-column layouts)
        try:
            return self._parse_with_pymupdf(pdf_path)
        except Exception as e:
            warnings = [f"pymupdf failed: {e}, trying pdfplumber..."]
            try:
                result = self._parse_with_pdfplumber(pdf_path)
                result.warnings.extend(warnings)
                return result
            except Exception as e2:
                raise RuntimeError(f"Both parsers failed: pymupdf={e}, pdfplumber={e2}")

    def _parse_with_pymupdf(self, pdf_path: Path) -> PDFExtractionResult:
        """Parse using pymupdf (fitz)."""
        doc = fitz.open(pdf_path)
        total_pages = min(len(doc), self.max_pages)

        pages = []
        full_text_parts = []
        total_chars = 0
        warnings = []

        for page_num in range(total_pages):
            page = doc[page_num]

            # Extract text with position info for column detection
            blocks = page.get_text("dict")["blocks"]

            # Extract plain text
            text = page.get_text("text")
            char_count = len(text)

            # Detect multi-column layout
            has_columns, column_boundaries = self._detect_columns(blocks)

            page_text = PageText(
                page_number=page_num + 1,
                text=text,
                char_count=char_count,
                has_columns=has_columns,
                column_boundaries=column_boundaries,
            )
            pages.append(page_text)

            full_text_parts.append(text)
            total_chars += char_count

            # Quality check
            if char_count < 50:
                warnings.append(f"Page {page_num + 1}: very low char count ({char_count})")

        doc.close()

        full_text = "\n\n".join(full_text_parts)
        avg_chars = total_chars / total_pages if total_pages > 0 else 0

        # Quality score: based on char density and completeness
        quality_score = self._calculate_quality(total_chars, total_pages, warnings)

        return PDFExtractionResult(
            full_text=full_text,
            pages=pages,
            total_pages=total_pages,
            total_chars=total_chars,
            avg_chars_per_page=avg_chars,
            extraction_method="pymupdf",
            quality_score=quality_score,
            warnings=warnings,
        )

    def _parse_with_pdfplumber(self, pdf_path: Path) -> PDFExtractionResult:
        """Parse using pdfplumber (fallback)."""
        with pdfplumber.open(pdf_path) as pdf:
            total_pages = min(len(pdf.pages), self.max_pages)

            pages = []
            full_text_parts = []
            total_chars = 0
            warnings = []

            for i, page in enumerate(pdf.pages[:total_pages]):
                text = page.extract_text() or ""
                char_count = len(text)

                # pdfplumber doesn't easily give column boundaries
                has_columns = False
                column_boundaries = []

                page_text = PageText(
                    page_number=i + 1,
                    text=text,
                    char_count=char_count,
                    has_columns=has_columns,
                    column_boundaries=column_boundaries,
                )
                pages.append(page_text)

                full_text_parts.append(text)
                total_chars += char_count

                if char_count < 50:
                    warnings.append(f"Page {i + 1}: very low char count ({char_count})")

        full_text = "\n\n".join(full_text_parts)
        avg_chars = total_chars / total_pages if total_pages > 0 else 0
        quality_score = self._calculate_quality(total_chars, total_pages, warnings)

        return PDFExtractionResult(
            full_text=full_text,
            pages=pages,
            total_pages=total_pages,
            total_chars=total_chars,
            avg_chars_per_page=avg_chars,
            extraction_method="pdfplumber",
            quality_score=quality_score,
            warnings=warnings,
        )

    def _detect_columns(self, blocks: list[dict]) -> tuple[bool, list[float]]:
        """
        Detect multi-column layout from text blocks.

        Returns (has_columns, column_boundaries_x_positions)
        """
        # Collect x-positions of text blocks
        x_positions = []
        for block in blocks:
            if block["type"] == 0:  # Text block
                bbox = block["bbox"]
                x_positions.append(bbox[0])  # x0 (left)

        if len(x_positions) < 4:
            return False, []

        # Cluster x-positions to find column boundaries
        x_positions.sort()
        gaps = [x_positions[i + 1] - x_positions[i] for i in range(len(x_positions) - 1)]

        # Find significant gaps (potential column separators)
        median_gap = sorted(gaps)[len(gaps) // 2] if gaps else 0
        significant_gaps = [g for g in gaps if g > median_gap * 3]

        if len(significant_gaps) >= 1:
            # Found column separators
            boundaries = []
            for i, gap in enumerate(gaps):
                if gap in significant_gaps:
                    # Approximate column boundary
                    left_x = x_positions[i]
                    right_x = x_positions[i + 1]
                    boundaries.append((left_x + right_x) / 2)
            return True, boundaries

        return False, []

    def _calculate_quality(
        self, total_chars: int, total_pages: int, warnings: list[str]
    ) -> float:
        """Calculate extraction quality score (0.0 - 1.0)."""
        if total_pages == 0:
            return 0.0

        # Base score from char density
        avg_chars = total_chars / total_pages
        density_score = min(avg_chars / 2000, 1.0)  # Expect ~2000 chars/page

        # Penalty for warnings
        warning_penalty = len(warnings) * 0.05

        # Penalty for very low total content
        if total_chars < 1000:
            density_score *= 0.5

        quality = max(0.0, density_score - warning_penalty)
        return min(1.0, quality)

    def extract_metadata(self, pdf_path: Path, extraction: PDFExtractionResult) -> PDFMetadata:
        """
        Extract metadata from PDF text content.

        Uses regex patterns to find DRE identifiers, dates, titles, etc.
        """
        text = extraction.full_text

        metadata = PDFMetadata(
            dre_id=self._extract_dre_id(text),
            eli_uri=self._extract_eli_uri(text),
            number=self._extract_number(text),
            title=self._extract_title(text),
            date_publication=self._extract_date(text, "publicação"),
            date_entry_force=self._extract_date(text, "entrada em vigor"),
            pages_start=None,
            pages_end=None,
            act_type=self._extract_act_type(text),
            series=self._extract_series(text),
            signatories=[],
            keywords=[],
            eurovoc_descriptors=[],
            legal_basis=[],
        )

        return metadata

    def _extract_dre_id(self, text: str) -> str | None:
        """Extract DRE identifier (e.g., 123456789)."""
        # DRE IDs are typically 9 digits
        patterns = [
            r"DRE\s*[:.]?\s*(\d{9})",
            r"Diário da República[^,\d]*[,.:]?\s*(\d{9})",
            r"^\s*(\d{9})\s*$",  # Standalone 9-digit number at start
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if match:
                return match.group(1)
        return None

    def _extract_eli_uri(self, text: str) -> str | None:
        """Extract ELI URI."""
        pattern = r"(https?://dre\.pt/eli/[^\s]+)"
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1).rstrip(".,)")
        return None

    def _extract_number(self, text: str) -> str | None:
        """Extract act number (e.g., 12/2024)."""
        patterns = [
            r"(Decreto-Lei|Lei|Portaria|Despacho|Regulamento)\s+n[º°]\.?\s*(\d+/\d{4})",
            r"(\d{1,3}/\d{4})",  # Generic number/year
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if match.lastindex == 2:
                    return match.group(2)
                return match.group(1)
        return None

    def _extract_title(self, text: str) -> str | None:
        """Extract act title."""
        # Title is usually in the first few lines
        lines = text.split("\n")[:10]
        for line in lines:
            line = line.strip()
            if any(keyword in line.lower() for keyword in [
                "decreto-lei", "lei n", "portaria", "despacho",
                "regulamento", "declaração", "resolução"
            ]) and len(line) > 10:
                return line
        return None

    def _extract_date(self, text: str, context: str) -> date | None:
        """Extract date near context keyword."""
        # Portuguese date patterns
        date_patterns = [
            rf"{context}\s*[:.]?\s*(\d{{1,2}}\s+de\s+\w+\s+de\s+\d{{4}})",
            rf"{context}\s*[:.]?\s*(\d{{1,2}}/\d{{1,2}}/\d{{4}})",
            rf"{context}\s*[:.]?\s*(\d{{4}}-\d{{2}}-\d{{2}})",
        ]

        month_map = {
            "janeiro": 1, "fevereiro": 2, "março": 3, "abril": 4,
            "maio": 5, "junho": 6, "julho": 7, "agosto": 8,
            "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12,
        }

        for pattern in date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                date_str = match.group(1)
                # Parse Portuguese date
                try:
                    if "de" in date_str:
                        parts = date_str.split(" de ")
                        day = int(parts[0])
                        month = month_map.get(parts[1].lower(), 1)
                        year = int(parts[2])
                        return date(year, month, day)
                    elif "/" in date_str:
                        parts = date_str.split("/")
                        return date(int(parts[2]), int(parts[1]), int(parts[0]))
                    elif "-" in date_str:
                        parts = date_str.split("-")
                        return date(int(parts[0]), int(parts[1]), int(parts[2]))
                except (ValueError, IndexError):
                    continue
        return None

    def _extract_act_type(self, text: str) -> str | None:
        """Extract act type from text."""
        type_keywords = {
            "DECRETO_LEI": ["decreto-lei", "decreto lei"],
            "LEI": ["lei n", "lei nº"],
            "PORTARIA": ["portaria"],
            "DESPACHO": ["despacho"],
            "DECRETO_REGULAMENTAR": ["decreto regulamentar"],
            "DECLARACAO_RETIFICACAO": ["declaração de retificação", "retificação"],
            "REPUBLICACAO": ["republicação", "republicacao"],
            "DECLARACAO": ["declaração"],
            "RESOLUCAO": ["resolução"],
            "REGULAMENTO": ["regulamento"],
        }

        text_lower = text.lower()
        for act_type, keywords in type_keywords.items():
            for kw in keywords:
                if kw in text_lower:
                    return act_type
        return "OUTRO"

    def _extract_series(self, text: str) -> str | None:
        """Extract series (I or II)."""
        patterns = [
            r"S[ée]rie\s+[I]+",
            r"S[ée]rie\s+[II]+",
            r"1[ªa]\s+[Ss]érie",
            r"2[ªa]\s+[Ss]érie",
            r"1[.\s]*[ªa]\s*[Ss]érie",  # Handles "1.ª Série" with ordinal
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                matched = match.group(0).upper()
                if "I" in matched and "II" not in matched:
                    return "SERIE_I"
                return "SERIE_II"
        return None
