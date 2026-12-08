"""HTTP client for the Oura Ring v2 usercollection API."""

import logging
from typing import Any

import httpx

from oura_ring_mcp.auth import TokenManager
from oura_ring_mcp.config import Settings

logger = logging.getLogger(__name__)


class OuraRingClient:
    """Makes authenticated, paginated requests to the Oura Ring API."""

    def __init__(
        self,
        auth: TokenManager,
        settings: Settings,
        http_client: httpx.AsyncClient,
    ):
        self._auth = auth
        self._settings = settings
        self._http = http_client

    def build_request_headers(self) -> dict[str, str]:
        """Build request headers for Oura Ring API requests."""
        return {
            "Accept": "application/json",
            "Authorization": f"Bearer {self._auth.get_access_token()}",
            "User-Agent": self._settings.user_agent,
        }

    async def _get(self, url: str, params: dict[str, Any]) -> httpx.Response:
        """Send an authenticated GET request to the Oura Ring API."""
        return await self._http.get(url, headers=self.build_request_headers(), params=params)

    async def _get_after_refresh(self, url: str, params: dict[str, Any]) -> httpx.Response:
        """Refresh the access token and retry a request once after a 401."""
        await self._auth.refresh_access_token()
        return await self._get(url, params)

    async def fetch_user_collection(
        self,
        endpoint: str,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        """Fetch a usercollection endpoint, aggregating pages via next_token.

        Endpoints that return a bare object without a ``data`` list (such as
        ``personal_info``) are returned as-is.
        """
        url = f"{self._settings.api_base}{endpoint}"
        params: dict[str, Any] = {
            "start_date": start_date,
            "end_date": end_date,
        }
        all_data: list[Any] = []

        while True:
            if (
                self._auth.get_access_token() is None
                or self._auth.get_refresh_token() is None
            ):
                await self._auth.load_or_fetch_tokens()

            request_params = {k: v for k, v in params.items() if v is not None}
            response = await self._get(url, request_params)

            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as error:
                if error.response.status_code != 401:
                    raise

                response = await self._get_after_refresh(url, request_params)
                response.raise_for_status()

            data = response.json()

            if "data" not in data:
                return data

            all_data.extend(data["data"])
            next_token = data.get("next_token")
            if not next_token:
                break

            params["next_token"] = next_token

        return {"data": all_data}
