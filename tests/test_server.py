"""Tests for the MCP server wiring and entrypoint."""

import logging
from typing import Any
from unittest.mock import AsyncMock

import pytest
import pytest_mock
from mcp.server.fastmcp import FastMCP

from oura_ring_mcp.server import SERVER_NAME, build_server, main

EXPECTED_TOOL_NAMES = {
    "get_multiple_daily_activity",
    "get_daily_cardiovascular_age",
    "get_multiple_daily_readiness",
    "get_multiple_daily_resilience",
    "get_multiple_daily_sleep",
    "get_multiple_daily_spo2",
    "get_multiple_daily_stress",
    "get_multiple_daily_enhanced_tags",
    "get_multiple_daily_heart_rate",
    "get_personal_information",
    "get_session_routes",
    "get_sleep_routes",
    "get_sleep_time",
    "get_vo2_max",
    "get_workout",
}


@pytest.mark.asyncio
async def test_build_server_registers_every_tool() -> None:
    client: Any = AsyncMock()

    server = build_server(client)
    tools = await server.list_tools()

    assert {tool.name for tool in tools} == EXPECTED_TOOL_NAMES
    assert len(tools) == len(EXPECTED_TOOL_NAMES)


@pytest.mark.asyncio
async def test_build_server_keeps_tool_docstrings_as_descriptions() -> None:
    client: Any = AsyncMock()

    server = build_server(client)
    tools = {tool.name: tool for tool in await server.list_tools()}

    description = tools["get_sleep_time"].description or ""
    assert "sleep times" in description
    assert "YYYY-MM-DD" in description


def test_main_runs_stdio_transport(
    mocker: pytest_mock.MockerFixture, caplog: pytest.LogCaptureFixture
) -> None:
    mock_run = mocker.patch.object(FastMCP, "run")

    with caplog.at_level(logging.INFO):
        main()

    mock_run.assert_called_once_with(transport="stdio")
    assert f"Starting {SERVER_NAME}" in caplog.text
