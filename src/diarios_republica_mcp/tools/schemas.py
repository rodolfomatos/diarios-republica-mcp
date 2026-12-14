"""
Pydantic schemas for MCP tool requests and responses.
"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field


class SearchFilters(BaseModel):
    """Filters for search_legislation tool."""

    type: list[str] | None = Field(
        default=None,
        description="Filter by act type",
        examples=[["DECRETO_LEI", "LEI"]],
    )
    series: list[str] | None = Field(
        default=None,
        description="Filter by series",
        examples=[["SERIE_I"]],
    )
    date_from: date | None = Field(
        default=None,
        description="Filter by publication date from (inclusive)",
        examples=["2024-01-01"],
    )
    date_to: date | None = Field(
        default=None,
        description="Filter by publication date to (inclusive)",
        examples=["2024-12-31"],
    )
    status: list[str] | None = Field(
        default=None,
        description="Filter by act status",
        examples=[["IN_FORCE"]],
    )
    legal_domain: list[str] | None = Field(
        default=None,
        description="Filter by legal domain (EuroVoc/CLERI)",
        examples=[["labor", "tax"]],
    )


class SearchLegislationRequest(BaseModel):
    """Request for search_legislation tool."""

    query: str = Field(
        ...,
        description="Free text search query (Portuguese)",
        min_length=1,
        max_length=500,
        examples=["trabalho remoto"],
    )
    filters: SearchFilters | None = Field(
        default=None,
        description="Optional filters to narrow results",
    )
    page: int = Field(
        default=1,
        ge=1,
        description="Page number (1-indexed)",
    )
    page_size: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Results per page (max 100)",
    )


class SearchResultItem(BaseModel):
    """Single search result item."""

    dre_id: str
    eli_uri: str
    number: str
    type: str
    series: str
    date_publication: date
    title: str
    summary: str | None = None
    status: str
    legal_domain: list[str] | None = None
    score: float = Field(..., ge=0.0, le=1.0, description="Relevance score")


class SearchLegislationResponse(BaseModel):
    """Response for search_legislation tool."""

    results: list[SearchResultItem]
    total: int
    page: int
    page_size: int


class GetActRequest(BaseModel):
    """Request for get_act tool."""

    identifier: str = Field(
        ...,
        description="Act identifier: DRE ID, ELI URI, or number (e.g., '12/2024')",
        min_length=1,
    )
    version: str | None = Field(
        default=None,
        description="Specific version date (YYYY-MM-DD) or 'latest'",
        pattern=r"^(latest|\d{4}-\d{2}-\d{2})$",
    )


class ActVersionInfo(BaseModel):
    """Version info for get_versions tool."""

    version_date: date
    changelog: str | None = None
    is_current: bool


class GetVersionsResponse(BaseModel):
    """Response for get_versions tool."""

    act_id: str
    versions: list[ActVersionInfo]


class ResolveCitationRequest(BaseModel):
    """Request for resolve_citation tool."""

    text: str = Field(
        ...,
        description="Free text potentially containing legal citations",
        min_length=1,
        max_length=5000,
    )


class ResolvedCitation(BaseModel):
    """Resolved citation from text."""

    original_text: str
    resolved: SearchResultItem | None = None
    confidence: float = Field(..., ge=0.0, le=1.0)
    reason: str | None = None


class ResolveCitationResponse(BaseModel):
    """Response for resolve_citation tool."""

    citations: list[ResolvedCitation]


class DailyChangesRequest(BaseModel):
    """Request for get_daily_changes tool."""

    target_date: date = Field(
        ...,
        description="Date to get changes for (YYYY-MM-DD)",
    )


class ChangeFeedItem(BaseModel):
    """Item in daily changes feed."""

    dre_id: str
    number: str
    type: str
    title: str
    change_type: str  # "published", "amended", "revoked", "rectified"
    change_date: date


class DailyChangesResponse(BaseModel):
    """Response for get_daily_changes tool."""

    target_date: date
    changes: list[ChangeFeedItem]


class ExportCorpusRequest(BaseModel):
    """Request for export_corpus tool."""

    filters: SearchFilters | None = None
    format: str = Field(
        default="jsonl",
        pattern="^(jsonl|parquet)$",
        description="Export format",
    )


class ExportCorpusResponse(BaseModel):
    """Response for export_corpus tool."""

    download_url: str
    expires_at: str
    format: str
    estimated_size_bytes: int
