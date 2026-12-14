"""
MCP Server for Diários da República.

Exposes Portuguese legislation as tools for AI assistants via the
Model Context Protocol (MCP) over stdio transport.
"""

from __future__ import annotations

import asyncio
import json
import logging
import signal
import sys
from contextlib import asynccontextmanager
from typing import Any

import structlog
from mcp.server import Server
from mcp.server.context import ServerRequestContext
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolResult,
    Implementation,
    InitializeResult,
    ListToolsResult,
    PaginatedRequestParams,
    PromptsCapability,
    ResourcesCapability,
    ServerCapabilities,
    TextContent,
    Tool,
    ToolsCapability,
)

from diarios_republica_mcp.config import get_settings
from diarios_republica_mcp.tools import get_act, search_legislation
from diarios_republica_mcp.tools.schemas import GetActRequest, SearchLegislationRequest

# Configure structlog for JSON output to stderr
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)


# Tool definitions
TOOLS = [
    Tool(
        name="search_legislation",
        description="Search Diários da República for legislation",
        inputSchema={
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Free text search (Portuguese)",
                    "minLength": 1,
                    "maxLength": 500,
                },
                "filters": {
                    "type": "object",
                    "properties": {
                        "type": {
                            "type": "array",
                            "items": {
                                "type": "string",
                                "enum": [
                                    "DECRETO_LEI",
                                    "LEI",
                                    "DECRETO_REGULAMENTAR",
                                    "PORTARIA",
                                    "DESPACHO",
                                    "DECLARACAO_RETIFICACAO",
                                    "REPUBLICACAO",
                                    "DECLARACAO",
                                    "RESOLUCAO",
                                    "REGULAMENTO",
                                    "OUTRO",
                                ],
                            },
                        },
                        "series": {
                            "type": "array",
                            "items": {
                                "type": "string",
                                "enum": ["SERIE_I", "SERIE_II"],
                            },
                        },
                        "date_from": {"type": "string", "format": "date"},
                        "date_to": {"type": "string", "format": "date"},
                        "status": {
                            "type": "array",
                            "items": {
                                "type": "string",
                                "enum": [
                                    "IN_FORCE",
                                    "REVOKED",
                                    "AMENDED",
                                    "CONSOLIDATED",
                                    "SUPERSEDED",
                                ],
                            },
                        },
                        "legal_domain": {
                            "type": "array",
                            "items": {"type": "string"},
                        },
                    },
                },
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "page_size": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20,
                },
            },
            "required": ["query"],
        },
    ),
    Tool(
        name="get_act",
        description="Get full act by DRE ID, ELI URI, or number (e.g., '12/2024')",
        inputSchema={
            "type": "object",
            "properties": {
                "identifier": {
                    "type": "string",
                    "description": "Act identifier: DRE ID, ELI URI, or number (e.g., '12/2024')",
                    "minLength": 1,
                },
                "version": {
                    "type": "string",
                    "description": "Specific version date (YYYY-MM-DD) or 'latest'",
                    "pattern": "^(latest|\\d{4}-\\d{2}-\\d{2})$",
                },
            },
            "required": ["identifier"],
        },
    ),
]


async def handle_list_tools(
    _context: ServerRequestContext[Any],
    _params: PaginatedRequestParams | None,
) -> ListToolsResult:
    """List available tools."""
    logger.info("tools.list", tool_count=len(TOOLS))
    return ListToolsResult(tools=TOOLS)


async def handle_call_tool(
    _context: ServerRequestContext[Any],
    name: str,
    arguments: dict[str, Any] | None,
) -> CallToolResult:
    """Handle tool calls."""
    logger.info("tools.call", tool=name, arguments=arguments)

    if name == "search_legislation":
        try:
            request = SearchLegislationRequest(**(arguments or {}))
            result = await search_legislation(
                query=request.query,
                filters=request.filters,
                page=request.page,
                page_size=request.page_size,
            )
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=result.model_dump_json(indent=2),
                    )
                ]
            )
        except Exception as e:
            logger.exception("tool_error", tool="search_legislation", error=str(e))
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=json.dumps(
                            {
                                "error": {
                                    "code": "INTERNAL_ERROR",
                                    "message": str(e),
                                }
                            }
                        ),
                    )
                ],
                isError=True,
            )

    if name == "get_act":
        try:
            request = GetActRequest(**(arguments or {}))
            result = await get_act(
                identifier=request.identifier,
                version=request.version,
            )
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=result.model_dump_json(indent=2),
                    )
                ]
            )
        except ValueError as e:
            # NOT_FOUND or AMBIGUOUS
            error_code = "NOT_FOUND" if "not found" in str(e).lower() else "AMBIGUOUS"
            logger.warning("tool_error", tool="get_act", error=str(e), code=error_code)
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=json.dumps(
                            {
                                "error": {
                                    "code": error_code,
                                    "message": str(e),
                                }
                            }
                        ),
                    )
                ],
                isError=True,
            )
        except Exception as e:
            logger.exception("tool_error", tool="get_act", error=str(e))
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=json.dumps(
                            {
                                "error": {
                                    "code": "INTERNAL_ERROR",
                                    "message": str(e),
                                }
                            }
                        ),
                    )
                ],
                isError=True,
            )

    return CallToolResult(
        content=[
            TextContent(
                type="text",
                text=json.dumps(
                    {
                        "error": {
                            "code": "TOOL_NOT_FOUND",
                            "message": f"Tool '{name}' not found",
                        }
                    }
                ),
            )
        ],
        isError=True,
    )


async def handle_initialize(
    client_name: str | None,
    client_version: str | None,
    protocol_version: str,
    _capabilities: dict[str, Any] | None,
) -> InitializeResult:
    """Handle MCP initialize handshake."""
    settings = get_settings()
    logger.info(
        "initialize",
        client_name=client_name,
        client_version=client_version,
        protocol_version=protocol_version,
        server_name=settings.server_name,
        server_version=settings.server_version,
    )

    return InitializeResult(
        protocol_version="2024-11-05",
        capabilities=ServerCapabilities(
            tools=ToolsCapability(list_changed=False),
            resources=ResourcesCapability(subscribe=False, list_changed=False),
            prompts=PromptsCapability(list_changed=False),
        ),
        server_info=Implementation(
            name=settings.server_name,
            version=settings.server_version,
        ),
    )


# Create MCP server instance with handlers
server = Server(
    name="diarios-republica-mcp",
    version="0.1.0",
    on_list_tools=handle_list_tools,
    on_call_tool=handle_call_tool,
)


@asynccontextmanager
async def server_lifespan(_server: Server) -> Any:
    """Server lifespan context manager for startup/shutdown."""
    settings = get_settings()
    logger.info(
        "server_starting",
        name=settings.server_name,
        version=settings.server_version,
    )
    try:
        yield None
    finally:
        logger.info("server_stopped")


async def run_server() -> None:
    """Run the MCP server over stdio transport."""
    get_settings()

    # Setup signal handlers for graceful shutdown
    shutdown_event = asyncio.Event()

    def signal_handler(signum: int, _frame: Any) -> None:
        logger.info("signal_received", signal=signum)
        shutdown_event.set()

    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, signal_handler)

    try:
        async with stdio_server() as (read_stream, write_stream):
            logger.info("stdio_transport_ready")
            # Use the server's lifespan
            async with server_lifespan(server):
                await server.run(
                    read_stream,
                    write_stream,
                    server.create_initialization_options(),
                )
    except asyncio.CancelledError:
        logger.info("server_cancelled")
    except Exception as e:
        logger.error("server_error", error=str(e), exc_info=True)
        raise


def main() -> None:
    """Entry point for `make run` / console script."""
    try:
        asyncio.run(run_server())
    except KeyboardInterrupt:
        logger.info("keyboard_interrupt")
        sys.exit(0)


if __name__ == "__main__":
    main()
