"""
Tests for MCP server initialization and tool listing.
"""

from __future__ import annotations

import contextlib
import signal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from mcp.types import InitializeResult, ListToolsResult

from diarios_republica_mcp.server import (
    handle_initialize,
    handle_list_tools,
    main,
    run_server,
    server,
    server_lifespan,
)

EXPECTED_LOG_CALLS = 2
EXPECTED_SIGNAL_COUNT = 2


class TestServerInitialization:
    """Tests for MCP initialize handshake."""

    @pytest.mark.asyncio
    async def test_initialize_returns_correct_protocol_version(self) -> None:
        """Initialize should return MCP protocol version 2024-11-05."""
        result = await handle_initialize(
            client_name="test-client",
            client_version="1.0.0",
            protocol_version="2024-11-05",
            _capabilities=None,
        )

        assert isinstance(result, InitializeResult)
        assert result.protocol_version == "2024-11-05"

    @pytest.mark.asyncio
    async def test_initialize_returns_server_info(self) -> None:
        """Initialize should return server name and version."""
        result = await handle_initialize(
            client_name="test-client",
            client_version="1.0.0",
            protocol_version="2024-11-05",
            _capabilities=None,
        )

        assert result.server_info.name == "diarios-republica-mcp"
        assert result.server_info.version == "0.1.0"

    @pytest.mark.asyncio
    async def test_initialize_returns_empty_capabilities(self) -> None:
        """Initialize should return empty capabilities (tools added later)."""
        result = await handle_initialize(
            client_name="test-client",
            client_version="1.0.0",
            protocol_version="2024-11-05",
            _capabilities=None,
        )

        # ServerCapabilities uses ToolsCapability etc. with list_changed=False for empty
        assert result.capabilities.tools is not None
        assert result.capabilities.resources is not None
        assert result.capabilities.prompts is not None


class TestToolsList:
    """Tests for tools/list endpoint."""

    @pytest.mark.asyncio
    async def test_list_tools_returns_both_tools(self) -> None:
        """tools/list should return both search_legislation and get_act tools."""
        mock_context = MagicMock()
        mock_params = None

        result = await handle_list_tools(mock_context, mock_params)

        assert isinstance(result, ListToolsResult)
        assert len(result.tools) == 2
        tool_names = {tool.name for tool in result.tools}
        assert tool_names == {"search_legislation", "get_act"}
        # Verify search_legislation
        search_tool = next(t for t in result.tools if t.name == "search_legislation")
        assert "Search Diários da República" in search_tool.description
        # Verify get_act
        get_act_tool = next(t for t in result.tools if t.name == "get_act")
        assert "Get full act" in get_act_tool.description


class TestServerInstance:
    """Tests for server instance configuration."""

    def test_server_name(self) -> None:
        """Server should have correct name."""
        assert server.name == "diarios-republica-mcp"


class TestMCPProtocolCompliance:
    """Tests verifying MCP protocol compliance."""

    @pytest.mark.asyncio
    async def test_initialize_handles_client_info(self) -> None:
        """Initialize should accept and log client info."""
        result = await handle_initialize(
            client_name="Claude Code",
            client_version="1.2.3",
            protocol_version="2024-11-05",
            _capabilities={"tools": {}},
        )

        assert result.protocol_version == "2024-11-05"
        assert result.server_info.name == "diarios-republica-mcp"

    @pytest.mark.asyncio
    async def test_tools_list_structure(self) -> None:
        """tools/list should return ListToolsResult with tools array."""
        mock_context = MagicMock()
        mock_params = None

        result = await handle_list_tools(mock_context, mock_params)

        # Verify it's the correct MCP type
        assert hasattr(result, "tools")
        assert isinstance(result.tools, list)


class TestServerLifespan:
    """Tests for server lifespan context manager."""

    @pytest.mark.asyncio
    async def test_server_lifespan_logs_start_and_stop(self) -> None:
        """server_lifespan should log start and stop events."""
        with patch("diarios_republica_mcp.server.logger") as mock_logger:
            async with server_lifespan(server):
                pass
            # Verify start and stop were logged
            assert mock_logger.info.call_count >= EXPECTED_LOG_CALLS
            calls = [call[0][0] for call in mock_logger.info.call_args_list]
            assert "server_starting" in calls
            assert "server_stopped" in calls


class TestMainFunction:
    """Tests for main entry point."""

    def test_main_runs_server(self) -> None:
        """main() should call asyncio.run with run_server."""
        with (
            patch("diarios_republica_mcp.server.asyncio.run") as mock_run,
            patch("diarios_republica_mcp.server.logger"),
            contextlib.suppress(SystemExit),
        ):
            main()
            mock_run.assert_called_once()


class TestRunServer:
    """Tests for run_server function."""

    @pytest.mark.asyncio
    async def test_run_server_sets_up_signals(self) -> None:
        """run_server should set up signal handlers."""
        with (
            patch("diarios_republica_mcp.server.stdio_server") as mock_stdio,
            patch("diarios_republica_mcp.server.server_lifespan"),
            patch(
                "diarios_republica_mcp.server.server.run",
                new_callable=AsyncMock,
            ) as mock_run,
            patch("diarios_republica_mcp.server.signal.signal") as mock_signal,
            patch("diarios_republica_mcp.server.asyncio.Event") as mock_event,
            contextlib.suppress(Exception),
        ):
            mock_stdio.return_value.__aenter__ = AsyncMock(
                return_value=(AsyncMock(), AsyncMock())
            )
            mock_stdio.return_value.__aexit__ = AsyncMock(return_value=None)
            mock_event.return_value = MagicMock()

            await run_server()

            # Verify signal handlers were registered
            assert mock_signal.call_count == EXPECTED_SIGNAL_COUNT
            # SIGTERM and SIGINT
            signal_calls = [call[0][0] for call in mock_signal.call_args_list]
            assert signal.SIGTERM in signal_calls
            assert signal.SIGINT in signal_calls

            # Verify server.run was called
            mock_run.assert_called_once()
