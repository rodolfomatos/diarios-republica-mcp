"""
MCP tools for Diários da República.
"""

from __future__ import annotations

from diarios_republica_mcp.tools.get_act import get_act
from diarios_republica_mcp.tools.schemas import (
    ActVersionInfo,
    ChangeFeedItem,
    DailyChangesRequest,
    DailyChangesResponse,
    ExportCorpusRequest,
    ExportCorpusResponse,
    GetActRequest,
    GetVersionsResponse,
    ResolveCitationRequest,
    ResolveCitationResponse,
    ResolvedCitation,
    SearchFilters,
    SearchLegislationRequest,
    SearchLegislationResponse,
    SearchResultItem,
)
from diarios_republica_mcp.tools.search import search_legislation

__all__ = [
    "SearchFilters",
    "SearchLegislationRequest",
    "SearchLegislationResponse",
    "SearchResultItem",
    "GetActRequest",
    "GetVersionsResponse",
    "ActVersionInfo",
    "ResolveCitationRequest",
    "ResolveCitationResponse",
    "ResolvedCitation",
    "DailyChangesRequest",
    "DailyChangesResponse",
    "ChangeFeedItem",
    "ExportCorpusRequest",
    "ExportCorpusResponse",
    "search_legislation",
    "get_act",
]
