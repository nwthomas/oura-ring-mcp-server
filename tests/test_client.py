"""Tests for the authenticated, paginated Oura Ring API client."""

from typing import Any
from unittest.mock import MagicMock

import httpx
import pytest

from oura_ring_mcp.auth import TokenManager
from oura_ring_mcp.client import OuraRingClient
from oura_ring_mcp.config import Settings
from oura_ring_mcp.endpoints import DAILY_ACTIVITY, PERSONAL_INFO


def make_client(
    settings: Settings, http_client: Any, with_tokens: bool = True
) -> OuraRingClient:
    """Build a client with an optional pre-seeded token pair."""
    auth = TokenManager(settings=settings, http_client=http_client)
    if with_tokens:
        auth.set_tokens("access", "refresh")
    return OuraRingClient(auth=auth, settings=settings, http_client=http_client)


def data_response(data: list[Any], next_token: str | None = None) -> MagicMock:
    """Build a mocked paginated usercollection response."""
    response = MagicMock()
    payload: dict[str, Any] = {"data": data}
    if next_token is not None:
        payload["next_token"] = next_token
    response.json = MagicMock(return_value=payload)
    response.raise_for_status = MagicMock()
    return response


def bare_response(payload: dict[str, Any]) -> MagicMock:
    """Build a mocked response for endpoints without a data list."""
    response = MagicMock()
    response.json = MagicMock(return_value=payload)
    response.raise_for_status = MagicMock()
    return response


@pytest.mark.asyncio
async def test_fetch_user_collection_success(
    settings: Settings, mock_http_client: Any
) -> None:
    mock_http_client.get.return_value = data_response([{"id": "1"}])
    client = make_client(settings, mock_http_client)

    result = await client.fetch_user_collection(
        DAILY_ACTIVITY, start_date="2025-01-01", end_date="2025-01-02"
    )

    assert result == {"data": [{"id": "1"}]}
    args, kwargs = mock_http_client.get.call_args
    assert args[0] == f"{settings.api_base}{DAILY_ACTIVITY}"
    assert kwargs["params"] == {"start_date": "2025-01-01", "end_date": "2025-01-02"}
    assert kwargs["headers"]["Authorization"] == "Bearer access"
    assert kwargs["headers"]["User-Agent"] == settings.user_agent


@pytest.mark.asyncio
async def test_fetch_user_collection_filters_none_params(
    settings: Settings, mock_http_client: Any
) -> None:
    mock_http_client.get.return_value = bare_response({"id": "abc"})
    client = make_client(settings, mock_http_client)

    await client.fetch_user_collection(PERSONAL_INFO)

    _, kwargs = mock_http_client.get.call_args
    assert kwargs["params"] == {}


@pytest.mark.asyncio
async def test_fetch_user_collection_returns_bare_object_without_data_key(
    settings: Settings, mock_http_client: Any
) -> None:
    mock_http_client.get.return_value = bare_response({"id": "abc", "age": 31})
    client = make_client(settings, mock_http_client)

    result = await client.fetch_user_collection(PERSONAL_INFO)

    assert result == {"id": "abc", "age": 31}


@pytest.mark.asyncio
async def test_fetch_user_collection_paginates_via_next_token(
    settings: Settings, mock_http_client: Any
) -> None:
    mock_http_client.get.side_effect = [
        data_response([{"id": "1"}], next_token="page-2"),
        data_response([{"id": "2"}]),
    ]
    client = make_client(settings, mock_http_client)

    result = await client.fetch_user_collection(
        DAILY_ACTIVITY, start_date="2025-01-01", end_date="2025-01-02"
    )

    assert result == {"data": [{"id": "1"}, {"id": "2"}]}
    assert mock_http_client.get.call_count == 2
    second_params = mock_http_client.get.call_args.kwargs["params"]
    assert second_params["next_token"] == "page-2"


@pytest.mark.asyncio
async def test_fetch_user_collection_raises_on_error(
    settings: Settings, mock_http_client: Any
) -> None:
    async def raise_runtime_error(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("Mocked exception")

    mock_http_client.get.side_effect = raise_runtime_error
    client = make_client(settings, mock_http_client)

    with pytest.raises(RuntimeError):
        await client.fetch_user_collection(DAILY_ACTIVITY)


@pytest.mark.asyncio
async def test_fetch_user_collection_refreshes_and_retries_on_401(
    settings: Settings, mock_http_client: Any, token_response: Any
) -> None:
    url = f"{settings.api_base}{DAILY_ACTIVITY}"
    request = httpx.Request("GET", url)
    unauthorized = httpx.Response(401, request=request)
    first_response = MagicMock()
    first_response.raise_for_status = MagicMock(
        side_effect=httpx.HTTPStatusError("401", request=request, response=unauthorized)
    )
    mock_http_client.get.side_effect = [first_response, data_response([{"id": "9"}])]
    mock_http_client.post.return_value = token_response
    client = make_client(settings, mock_http_client)

    result = await client.fetch_user_collection(
        DAILY_ACTIVITY, start_date="2025-01-01", end_date="2025-01-02"
    )

    assert result == {"data": [{"id": "9"}]}
    assert mock_http_client.post.called
    assert mock_http_client.get.call_count == 2


@pytest.mark.asyncio
async def test_fetch_user_collection_propagates_non_401_errors(
    settings: Settings, mock_http_client: Any
) -> None:
    url = f"{settings.api_base}{DAILY_ACTIVITY}"
    request = httpx.Request("GET", url)
    server_error = httpx.Response(500, request=request)
    first_response = MagicMock()
    first_response.raise_for_status = MagicMock(
        side_effect=httpx.HTTPStatusError(
            "500", request=request, response=server_error
        )
    )
    mock_http_client.get.return_value = first_response
    client = make_client(settings, mock_http_client)

    with pytest.raises(httpx.HTTPStatusError):
        await client.fetch_user_collection(DAILY_ACTIVITY)


@pytest.mark.asyncio
async def test_fetch_user_collection_loads_tokens_when_missing(
    settings: Settings, mock_http_client: Any, token_response: Any
) -> None:
    mock_http_client.post.return_value = token_response
    mock_http_client.get.return_value = data_response([{"id": "1"}])
    client = make_client(settings, mock_http_client, with_tokens=False)

    await client.fetch_user_collection(DAILY_ACTIVITY)

    payload = mock_http_client.post.call_args.kwargs["data"]
    assert payload["grant_type"] == "authorization_code"
    headers = mock_http_client.get.call_args.kwargs["headers"]
    assert headers["Authorization"] == "Bearer mock_access_token"
