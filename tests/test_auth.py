"""Tests for the OAuth2 token lifecycle."""

import dataclasses
import json
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from oura_ring_mcp.auth import OuraRingAuthError, TokenManager
from oura_ring_mcp.config import Settings


def error_response(status_code: int, error: str, description: str) -> MagicMock:
    """Build a mocked OAuth error response."""
    return MagicMock(
        status_code=status_code,
        json=MagicMock(return_value={"error": error, "error_description": description}),
    )


def test_set_and_get_tokens(settings: Settings) -> None:
    manager = TokenManager(settings=settings, http_client=AsyncMock())
    manager.set_tokens("access", "refresh")

    assert manager.get_access_token() == "access"
    assert manager.get_refresh_token() == "refresh"


def test_save_tokens_writes_file_atomically(settings: Settings) -> None:
    manager = TokenManager(settings=settings, http_client=AsyncMock())
    manager.set_tokens("access", "refresh")

    manager.save_tokens()

    data = json.loads(settings.token_path.read_text(encoding="utf-8"))
    assert data == {"access_token": "access", "refresh_token": "refresh"}


@pytest.mark.asyncio
async def test_load_or_fetch_tokens_reads_from_disk(
    settings: Settings, mock_http_client: Any
) -> None:
    settings.token_path.write_text(
        json.dumps({"access_token": "disk_access", "refresh_token": "disk_refresh"}),
        encoding="utf-8",
    )
    manager = TokenManager(settings=settings, http_client=mock_http_client)

    await manager.load_or_fetch_tokens()

    assert manager.get_access_token() == "disk_access"
    assert manager.get_refresh_token() == "disk_refresh"
    mock_http_client.post.assert_not_called()


@pytest.mark.asyncio
async def test_load_or_fetch_tokens_exchanges_user_code_when_missing(
    settings: Settings, mock_http_client: Any, token_response: Any
) -> None:
    mock_http_client.post.return_value = token_response
    manager = TokenManager(settings=settings, http_client=mock_http_client)

    await manager.load_or_fetch_tokens()

    assert manager.get_access_token() == "mock_access_token"
    assert manager.get_refresh_token() == "mock_refresh_token"

    payload = mock_http_client.post.call_args.kwargs["data"]
    assert payload["grant_type"] == "authorization_code"
    assert payload["code"] == "test_user_code"
    assert settings.token_path.exists()


@pytest.mark.asyncio
async def test_fetch_tokens_includes_redirect_uri(
    settings: Settings, mock_http_client: Any, token_response: Any
) -> None:
    settings_with_redirect = dataclasses.replace(
        settings, redirect_uri="https://example.test"
    )
    mock_http_client.post.return_value = token_response
    manager = TokenManager(settings=settings_with_redirect, http_client=mock_http_client)

    await manager.fetch_tokens()

    payload = mock_http_client.post.call_args.kwargs["data"]
    assert payload["grant_type"] == "authorization_code"
    assert payload["redirect_uri"] == "https://example.test"


@pytest.mark.asyncio
async def test_fetch_tokens_raises_when_token_pair_missing(
    settings: Settings, mock_http_client: Any
) -> None:
    mock_http_client.post.return_value = MagicMock(
        status_code=200, json=MagicMock(return_value={"access_token": "only_access"})
    )
    manager = TokenManager(settings=settings, http_client=mock_http_client)

    with pytest.raises(OuraRingAuthError, match="access/refresh token pair"):
        await manager.fetch_tokens()


@pytest.mark.asyncio
async def test_fetch_tokens_raises_on_non_json_response(
    settings: Settings, mock_http_client: Any
) -> None:
    mock_http_client.post.return_value = MagicMock(
        status_code=500, json=MagicMock(side_effect=ValueError("not json"))
    )
    manager = TokenManager(settings=settings, http_client=mock_http_client)

    with pytest.raises(OuraRingAuthError, match="non-JSON response"):
        await manager.fetch_tokens()


@pytest.mark.asyncio
async def test_refresh_access_token_uses_refresh_grant_without_redirect_uri(
    settings: Settings, mock_http_client: Any, token_response: Any
) -> None:
    mock_http_client.post.return_value = token_response
    manager = TokenManager(settings=settings, http_client=mock_http_client)
    manager.set_tokens("stale_access", "stale_refresh")

    await manager.refresh_access_token()

    payload = mock_http_client.post.call_args.kwargs["data"]
    assert payload["grant_type"] == "refresh_token"
    assert payload["refresh_token"] == "stale_refresh"
    assert "redirect_uri" not in payload
    assert manager.get_refresh_token() == "mock_refresh_token"


@pytest.mark.asyncio
async def test_refresh_access_token_raises_on_invalid_grant(
    settings: Settings, mock_http_client: Any
) -> None:
    mock_http_client.post.return_value = error_response(
        400, "invalid_grant", "Refresh token is invalid."
    )
    manager = TokenManager(settings=settings, http_client=mock_http_client)
    manager.set_tokens("stale_access", "stale_refresh")

    with pytest.raises(OuraRingAuthError, match="invalid_grant"):
        await manager.refresh_access_token()

    assert manager.get_refresh_token() is None
    assert not settings.token_path.exists()


@pytest.mark.asyncio
async def test_refresh_access_token_keeps_tokens_on_invalid_client(
    settings: Settings, mock_http_client: Any
) -> None:
    mock_http_client.post.return_value = error_response(
        400, "invalid_client", "Client credentials are invalid."
    )
    manager = TokenManager(settings=settings, http_client=mock_http_client)
    manager.set_tokens("stale_access", "stale_refresh")

    with pytest.raises(OuraRingAuthError, match="invalid_client"):
        await manager.refresh_access_token()

    assert manager.get_refresh_token() == "stale_refresh"


@pytest.mark.asyncio
async def test_refresh_access_token_loads_tokens_when_missing(
    settings: Settings, mock_http_client: Any, token_response: Any
) -> None:
    mock_http_client.post.return_value = token_response
    manager = TokenManager(settings=settings, http_client=mock_http_client)

    await manager.refresh_access_token()

    # With no tokens on hand, the refresh path first exchanges the user code,
    # then refreshes the freshly issued pair.
    grant_types = [
        call.kwargs["data"]["grant_type"]
        for call in mock_http_client.post.call_args_list
    ]
    assert grant_types == ["authorization_code", "refresh_token"]
