"""
MCP tool: search_legislation

Full-text search for Diários da República legislation using FTS5.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from diarios_republica_mcp.db import get_database
from diarios_republica_mcp.tools.schemas import (
    SearchFilters,
    SearchLegislationRequest,
    SearchLegislationResponse,
    SearchResultItem,
)


class SearchTool:
    """Implements search_legislation MCP tool."""

    def __init__(self, session: AsyncSession | None = None) -> None:
        self._session = session
        self._db = get_database()

    @property
    def session(self) -> AsyncSession:
        if self._session is None:
            raise RuntimeError("Session not initialized. Use async context manager.")
        return self._session

    async def __aenter__(self) -> SearchTool:
        self._session = self._db.session_factory()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._session is not None:
            await self._session.close()
            self._session = None

    def _build_fts_query(self, query: str) -> str:
        """
        Build FTS5 query string with proper escaping.

        FTS5 special characters: " * + - ( ) ~
        """
        # Escape special characters
        escaped = query.replace('"', '""')
        # Split into terms and wrap each in quotes for phrase matching
        terms = escaped.split()
        if not terms:
            return '""'
        # Use OR between terms for broader matching
        return " OR ".join(f'"{term}*"' for term in terms)

    def _build_filters(
        self, filters: SearchFilters | None
    ) -> tuple[str, dict[str, Any]]:
        """Build WHERE clause and parameters for filters."""
        conditions = []
        params = {}

        if filters is None:
            return "1=1", params

        if filters.type:
            placeholders = ", ".join(f":type_{i}" for i in range(len(filters.type)))
            conditions.append(f"a.type IN ({placeholders})")
            for i, v in enumerate(filters.type):
                params[f"type_{i}"] = v

        if filters.series:
            placeholders = ", ".join(f":series_{i}" for i in range(len(filters.series)))
            conditions.append(f"a.series IN ({placeholders})")
            for i, v in enumerate(filters.series):
                params[f"series_{i}"] = v

        if filters.date_from:
            conditions.append("a.date_publication >= :date_from")
            params["date_from"] = filters.date_from

        if filters.date_to:
            conditions.append("a.date_publication <= :date_to")
            params["date_to"] = filters.date_to

        if filters.status:
            placeholders = ", ".join(f":status_{i}" for i in range(len(filters.status)))
            conditions.append(f"a.status IN ({placeholders})")
            for i, v in enumerate(filters.status):
                params[f"status_{i}"] = v

        if filters.legal_domain:
            # Join with acts_fts to filter by legal_domain (would need domain column)
            # For now, skip this filter - would need acts table to have legal_domain column
            pass

        where_clause = " AND ".join(conditions) if conditions else "1=1"
        return where_clause, params

    async def search(self, request: SearchLegislationRequest) -> SearchLegislationResponse:
        """
        Execute search_legislation query.

        Returns paginated results with relevance scores from FTS5.
        """
        fts_query = self._build_fts_query(request.query)
        where_clause, params = self._build_filters(request.filters)

        # Add pagination params
        offset = (request.page - 1) * request.page_size
        params.update({"limit": request.page_size, "offset": offset})

        # Main query: search FTS5 and join with acts table
        query = text(f"""
            SELECT
                a.dre_id,
                a.eli_uri,
                a.number,
                a.type,
                a.series,
                a.date_publication,
                a.title,
                a.summary,
                a.status,
                -- Legal domain would come from a separate table/column
                bm25(acts_fts) as rank
            FROM acts_fts
            JOIN acts a ON acts_fts.id = a.id
            WHERE acts_fts MATCH :fts_query
            AND {where_clause}
            ORDER BY rank
            LIMIT :limit OFFSET :offset
        """)

        params["fts_query"] = fts_query

        # Execute search
        result = await self.session.execute(query, params)
        rows = result.fetchall()

        # Count total results (without pagination)
        count_query = text(f"""
            SELECT COUNT(*)
            FROM acts_fts
            JOIN acts a ON acts_fts.id = a.id
            WHERE acts_fts MATCH :fts_query
            AND {where_clause}
        """)
        count_params = {k: v for k, v in params.items() if k not in {"limit", "offset"}}
        count_result = await self.session.execute(count_query, count_params)
        total = count_result.scalar() or 0

        # Convert to response items
        results = []
        for row in rows:
            # Convert bm25 rank to 0-1 score (lower bm25 = higher relevance)
            # bm25 returns negative values for better matches
            rank = row.rank if row.rank is not None else 0.0
            score = max(0.0, min(1.0, 1.0 / (1.0 + abs(rank))))

            results.append(
                SearchResultItem(
                    dre_id=row.dre_id,
                    eli_uri=row.eli_uri,
                    number=row.number,
                    type=row.type,
                    series=row.series,
                    date_publication=row.date_publication,
                    title=row.title,
                    summary=row.summary,
                    status=row.status,
                    legal_domain=None,  # Would need separate lookup
                    score=score,
                )
            )

        return SearchLegislationResponse(
            results=results,
            total=total,
            page=request.page,
            page_size=request.page_size,
        )


async def search_legislation(
    query: str,
    filters: SearchFilters | None = None,
    page: int = 1,
    page_size: int = 20,
) -> SearchLegislationResponse:
    """MCP tool entry point for search_legislation."""
    async with SearchTool() as tool:
        request = SearchLegislationRequest(
            query=query,
            filters=filters,
            page=page,
            page_size=page_size,
        )
        return await tool.search(request)
