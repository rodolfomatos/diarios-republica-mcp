"""
MCP Server for Diários da República.

Exposes Portuguese legislation as tools for AI assistants via the
Model Context Protocol (MCP) over stdio transport.
"""

from __future__ import annotations

import asyncio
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
    Implementation,
    InitializeResult,
    ListToolsResult,
    PaginatedRequestParams,
    PromptsCapability,
    ResourcesCapability,
    ServerCapabilities,
    ToolsCapability,
)

from diarios_republica_mcp.config import get_settings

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


async def handle_list_tools(
    _context: ServerRequestContext[Any],
    _params: PaginatedRequestParams | None,
) -> ListToolsResult:
    """List available tools (empty for now - T002 skeleton)."""
    logger.info("tools.list", tool_count=0)
    return ListToolsResult(tools=[])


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
    # on_initialize is handled by the runner; we can't override it directly
    # but we can use middleware or lifespan for custom init logic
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
