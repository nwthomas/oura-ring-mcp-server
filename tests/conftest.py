"""Shared fixtures for the Oura Ring MCP server tests."""

from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from oura_ring_mcp.config import Settings


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    """Settings with placeholder credentials and a temporary token file."""
    return Settings(
        client_id="test_client_id",
        client_secret="test_client_secret",
        user_code="test_user_code",
        redirect_uri="",
        oauth_token_url="https://api.ouraring.com/oauth/token",
        api_base="https://api.ouraring.com",
        token_path=tmp_path / "tokens.json",
        timeout_seconds=5.0,
        user_agent="test-agent/0.0.0",
    )


@pytest.fixture
def mock_http_client() -> Any:
    """A mocked httpx.AsyncClient for injection into auth and client objects."""
    return AsyncMock()


@pytest.fixture
def token_response() -> MagicMock:
    """A mocked successful OAuth token response."""
    return MagicMock(
        status_code=200,
        json=MagicMock(
            return_value={
                "access_token": "mock_access_token",
                "refresh_token": "mock_refresh_token",
            }
        ),
    )
