"""Runtime configuration for the Oura Ring MCP server.

Configuration is resolved from environment variables (and an optional local
``.env`` file) once at server startup via :func:`load_settings`, rather than
at module import time, so tests can construct :class:`Settings` directly.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

API_BASE = "https://api.ouraring.com"
DEFAULT_OAUTH_TOKEN_URL = f"{API_BASE}/oauth/token"
DEFAULT_TIMEOUT_SECONDS = 5.0
DEFAULT_USER_AGENT = "oura-ring-mcp-server/0.1.0"
DEFAULT_TOKEN_FILE_NAME = "tokens.json"


@dataclass(frozen=True)
class Settings:
    """Resolved configuration values used across the server."""

    client_id: str
    client_secret: str
    user_code: str
    redirect_uri: str
    oauth_token_url: str
    api_base: str
    token_path: Path
    timeout_seconds: float
    user_agent: str


def load_settings() -> Settings:
    """Read configuration from the environment and a local ``.env`` file."""
    load_dotenv()

    return Settings(
        client_id=os.getenv("OURA_RING_CLIENT_ID", ""),
        client_secret=os.getenv("OURA_RING_CLIENT_SECRET", ""),
        user_code=os.getenv("OURA_RING_USER_CODE", ""),
        redirect_uri=os.getenv("OURA_RING_REDIRECT_URI", ""),
        oauth_token_url=os.getenv(
            "OURA_RING_OAUTH_TOKEN_URL", DEFAULT_OAUTH_TOKEN_URL
        ),
        api_base=API_BASE,
        token_path=Path(DEFAULT_TOKEN_FILE_NAME),
        timeout_seconds=DEFAULT_TIMEOUT_SECONDS,
        user_agent=DEFAULT_USER_AGENT,
    )
