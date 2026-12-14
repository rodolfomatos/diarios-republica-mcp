"""
MCP tool: get_act

Retrieve a full act by identifier (DRE ID, ELI URI, or number).
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from diarios_republica_mcp.db import get_database
from diarios_republica_mcp.db.models import Act
from diarios_republica_mcp.tools.schemas import (
    SearchResultItem,
)


class GetActTool:
    """Implements get_act MCP tool."""

    def __init__(self, session: AsyncSession | None = None) -> None:
        self._session = session
        self._db = get_database()

    @property
    def session(self) -> AsyncSession:
        if self._session is None:
            raise RuntimeError("Session not initialized. Use async context manager.")
        return self._session

    async def __aenter__(self) -> GetActTool:
        self._session = self._db.session_factory()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._session is not None:
            await self._session.close()
            self._session = None

    def _resolve_identifier(self, identifier: str) -> tuple[str, str]:
        """
        Determine identifier type and normalize.

        Returns: (identifier_type, normalized_identifier)
        identifier_type: "dre_id", "eli_uri", or "number"
        """
        identifier = identifier.strip()

        # ELI URI
        if identifier.startswith("http://dre.pt/eli/") or identifier.startswith("https://dre.pt/eli/"):
            return "eli_uri", identifier

        # DRE ID (9 digits)
        if identifier.isdigit() and len(identifier) == 9:
            return "dre_id", identifier

        # Number format (e.g., "12/2024")
        if "/" in identifier and identifier.count("/") == 1:
            parts = identifier.split("/")
            if parts[0].isdigit() and parts[1].isdigit() and len(parts[1]) == 4:
                return "number", identifier

        # Default: treat as number
        return "number", identifier

    async def get_act(
        self,
        identifier: str,
        version: str | None = None,
    ) -> SearchResultItem:
        """
        Retrieve act by identifier.

        Args:
            identifier: DRE ID, ELI URI, or number (e.g., "12/2024")
            version: Specific version date (YYYY-MM-DD) or "latest"

        Returns:
            Full act data

        Raises:
            ValueError: If act not found or ambiguous
        """
        id_type, norm_id = self._resolve_identifier(identifier)

        # Build query based on identifier type
        if id_type == "eli_uri":
            stmt = select(Act).where(Act.eli_uri == norm_id)
        elif id_type == "dre_id":
            stmt = select(Act).where(Act.dre_id == norm_id)
        else:  # number
            stmt = select(Act).where(Act.number == norm_id)

        # Handle version parameter
        if version and version != "latest":
            try:
                version_date = date.fromisoformat(version)
                # Join with act_versions to get specific version
                stmt = stmt.join(Act.versions).where(Act.versions.any(
                    Act.version_date == version_date
                ))
            except ValueError:
                raise ValueError(f"Invalid version date format: {version}. Use YYYY-MM-DD or 'latest'")

        result = await self.session.execute(stmt)
        acts = result.scalars().all()

        if not acts:
            raise ValueError(f"Act not found: {identifier}")

        if len(acts) > 1:
            # Try to disambiguate
            if id_type == "number" and version is None:
                # For number without version, return latest
                acts.sort(key=lambda a: a.date_publication, reverse=True)
                act = acts[0]
            else:
                raise ValueError(
                    f"Ambiguous identifier: {identifier} matches {len(acts)} acts. "
                    f"Specify version or use more specific identifier."
                )
        else:
            act = acts[0]

        # Convert to SearchResultItem
        return SearchResultItem(
            dre_id=act.dre_id,
            eli_uri=act.eli_uri,
            number=act.number,
            type=act.type.value,
            series=act.series.value,
            date_publication=act.date_publication,
            title=act.title,
            summary=act.summary,
            status=act.status.value,
            legal_domain=None,  # Would need separate lookup
            score=1.0,  # Exact match
        )


async def get_act(
    identifier: str,
    version: str | None = None,
) -> SearchResultItem:
    """MCP tool entry point for get_act."""
    async with GetActTool() as tool:
        return await tool.get_act(identifier=identifier, version=version)
