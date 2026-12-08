"""MCP server entrypoint for the Oura Ring MCP server."""

import logging
import sys

import httpx
from mcp.server.fastmcp import FastMCP

from oura_ring_mcp.auth import TokenManager
from oura_ring_mcp.client import OuraRingClient
from oura_ring_mcp.config import load_settings
from oura_ring_mcp.tools import register_tools

logger = logging.getLogger(__name__)

SERVER_NAME = "oura-ring-mcp-server"


def build_server(client: OuraRingClient) -> FastMCP:
    """Create a FastMCP server with all Oura Ring tools registered."""
    server = FastMCP(name=SERVER_NAME)
    register_tools(server, client)
    return server


def main() -> None:
    """Start the MCP server using the stdio transport."""
    logging.basicConfig(level=logging.INFO, stream=sys.stderr)

    settings = load_settings()
    http_client = httpx.AsyncClient(timeout=settings.timeout_seconds)
    auth = TokenManager(settings=settings, http_client=http_client)
    client = OuraRingClient(auth=auth, settings=settings, http_client=http_client)

    server = build_server(client)
    logger.info("Starting %s (stdio transport)", SERVER_NAME)
    server.run(transport="stdio")
