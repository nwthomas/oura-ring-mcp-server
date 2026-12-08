"""OAuth2 token lifecycle for the Oura Ring API.

The :class:`TokenManager` fetches a token pair from a one-time user code,
caches it in memory, persists it to disk, and refreshes it as needed. An
httpx client is injected so tests can supply a mock without touching the
network.
"""

import asyncio
import json
import logging
import os
from typing import Any

import httpx

from oura_ring_mcp.config import Settings

ACCESS_TOKEN_KEY = "access_token"
REFRESH_TOKEN_KEY = "refresh_token"

logger = logging.getLogger(__name__)


class OuraRingAuthError(RuntimeError):
    """Raised when Oura OAuth token exchange or refresh fails."""

    def __init__(self, message: str, error_code: str | None = None):
        super().__init__(message)
        self.error_code = error_code


class TokenManager:
    """Fetches, caches, persists, and refreshes Oura OAuth tokens."""

    def __init__(self, settings: Settings, http_client: httpx.AsyncClient):
        self._settings = settings
        self._http = http_client
        self._tokens: dict[str, str] = {}
        self._refresh_lock = asyncio.Lock()

    async def load_or_fetch_tokens(self) -> None:
        """Load tokens from disk, or exchange the configured user code on first run."""
        if self.get_access_token() is not None and self.get_refresh_token() is not None:
            return

        try:
            with open(
                self._settings.token_path, "r", encoding="utf-8"
            ) as token_file:
                self._tokens.clear()
                self._tokens.update(json.load(token_file))
        except FileNotFoundError:
            self._tokens.clear()

        logger.info("Tokens loaded from file (present: %s)", bool(self._tokens))

        if self.get_access_token() is None or self.get_refresh_token() is None:
            await self.fetch_tokens()

    def save_tokens(self) -> None:
        """Save tokens to disk with an atomic replace."""
        token_path = self._settings.token_path
        temporary_path = token_path.with_name(f".{token_path.name}.tmp")

        with open(temporary_path, "w", encoding="utf-8") as token_file:
            json.dump(self._tokens, token_file)
        os.replace(temporary_path, token_path)

    def delete_tokens(self) -> None:
        """Delete tokens from memory and disk."""
        self._tokens.clear()

        try:
            os.remove(self._settings.token_path)
        except FileNotFoundError:
            pass

    def set_tokens(self, access_token: str, refresh_token: str) -> None:
        """Set tokens in memory."""
        self._tokens[ACCESS_TOKEN_KEY] = access_token
        self._tokens[REFRESH_TOKEN_KEY] = refresh_token

    def get_access_token(self) -> str | None:
        """Return the current access token."""
        return self._tokens.get(ACCESS_TOKEN_KEY)

    def get_refresh_token(self) -> str | None:
        """Return the current refresh token."""
        return self._tokens.get(REFRESH_TOKEN_KEY)

    def _raise_for_token_error(
        self, response: httpx.Response, data: dict[str, Any]
    ) -> None:
        """Raise a useful auth error for OAuth error responses."""
        if response.status_code < 400:
            return

        error = data.get("error", "unknown_error")
        description = data.get("error_description", "No error description provided.")
        raise OuraRingAuthError(
            f"Oura token request failed ({response.status_code} {error}): {description}",
            error_code=error,
        )

    def _require_token_pair(self, data: dict[str, Any], action: str) -> tuple[str, str]:
        """Extract an access/refresh token pair or raise a clear error."""
        if (
            ACCESS_TOKEN_KEY not in data
            or REFRESH_TOKEN_KEY not in data
        ):
            raise OuraRingAuthError(
                f"Oura {action} response did not include an access/refresh token pair."
            )

        return data[ACCESS_TOKEN_KEY], data[REFRESH_TOKEN_KEY]

    async def _post_token_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Send an OAuth token request and return the parsed JSON body."""
        response = await self._http.post(self._settings.oauth_token_url, data=payload)

        try:
            data = response.json()
        except ValueError as error:
            raise OuraRingAuthError(
                f"Oura token request returned non-JSON response ({response.status_code})"
            ) from error

        self._raise_for_token_error(response, data)
        return data

    async def fetch_tokens(self) -> None:
        """Exchange the configured user code for an access/refresh token pair."""
        payload: dict[str, Any] = {
            "grant_type": "authorization_code",
            "code": self._settings.user_code,
            "client_id": self._settings.client_id,
            "client_secret": self._settings.client_secret,
        }
        if self._settings.redirect_uri:
            payload["redirect_uri"] = self._settings.redirect_uri

        access_token, refresh_token = self._require_token_pair(
            await self._post_token_request(payload), "authorization-code exchange"
        )
        self.set_tokens(access_token, refresh_token)
        self.save_tokens()

    async def refresh_access_token(self) -> None:
        """Refresh and persist the access/refresh token pair."""
        async with self._refresh_lock:
            if self.get_refresh_token() is None:
                await self.load_or_fetch_tokens()

            try:
                access_token, refresh_token = self._require_token_pair(
                    await self._post_token_request(
                        {
                            "grant_type": "refresh_token",
                            "refresh_token": self.get_refresh_token(),
                            "client_id": self._settings.client_id,
                            "client_secret": self._settings.client_secret,
                        }
                    ),
                    "refresh",
                )
            except OuraRingAuthError as error:
                if error.error_code == "invalid_grant":
                    self.delete_tokens()
                raise

            self.set_tokens(access_token, refresh_token)
            self.save_tokens()
