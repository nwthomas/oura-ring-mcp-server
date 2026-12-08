# AGENTS.md

This file provides guidance to coding agents when working with code in this repository.

## Project Overview

This is a Model Context Protocol (MCP) server that wraps the Oura Ring API, enabling LLM clients (like Claude Desktop) to query health data from Oura Ring devices. The server uses OAuth2 authentication with automatic token refresh and runs on stdio transport.

## Development Commands

### Environment Setup

```bash
# Install dependencies and sync environment (run after cloning)
make sync

# Create virtual environment (manual activation required after)
make venv
# Then run: source .venv/bin/activate
```

### Running and Testing

```bash
# Run the MCP server
make run

# Run all tests (requires activated venv)
make test

# Type check with ty (config in pyproject.toml under [tool.ty])
make typecheck

# Clean UV cache
make nuke
```

### Prerequisites

- Python 3.14+ (managed via pyenv)
- `uv` package manager
- Valid Oura Ring OAuth2 credentials in `.env` file

## Architecture

### Core Structure

All source lives in a single installable package, `src/oura_ring_mcp/`.

**Entry Point**: The `oura-ring-mcp` console script (defined in `pyproject.toml` under `[project.scripts]`) calls `main()` in `server.py`, which loads configuration, wires up the auth/client stack, and launches the MCP server on stdio transport. `python -m oura_ring_mcp` does the same.

**MCP Layer** (`src/oura_ring_mcp/`):

- `server.py`: Creates the FastMCP instance via `build_server()` and defines the `main()` entrypoint
- `tools.py`: `register_tools(server, client)` registers every tool using `@server.tool()` decorators
- Each tool is a thin async wrapper that calls the shared `OuraRingClient.fetch_user_collection()`
- Tools accept date ranges in `YYYY-MM-DD` format and return data as dictionaries

**Oura Ring Integration** (`src/oura_ring_mcp/`):

- `client.py`: `OuraRingClient` handles authenticated requests, pagination via `next_token`, and 401 retry-after-refresh
- `auth.py`: `TokenManager` handles OAuth2 token fetch, refresh, in-memory caching, and atomic disk persistence
- `endpoints.py`: Usercollection endpoint path constants
- `config.py`: `Settings` dataclass and `load_settings()`, which reads environment variables (and `.env`) once at startup

**Token Management Flow**:

1. On first API request, `TokenManager.load_or_fetch_tokens()` loads tokens from `tokens.json`
2. If tokens don't exist, fetches them using `OURA_RING_USER_CODE` from `.env`
3. On 401 responses, refreshes the access token using the refresh token and retries once
4. Tokens are cached in-memory and persisted to `tokens.json`

**Request Flow**:

1. MCP tool receives request with date range
2. `OuraRingClient.fetch_user_collection()` constructs the Oura Ring API URL and params
3. The client handles authentication, pagination via `next_token`, and aggregates results
4. All data across pages is collected and returned as `{"data": [...]}`

### OAuth2 Setup

Initial setup requires manual OAuth2 flow (documented in README):

1. Create Oura Ring application at developer portal
2. Get `client_id`, `client_secret`, and user authorization `code`
3. Store in `.env` as `OURA_RING_CLIENT_ID`, `OURA_RING_CLIENT_SECRET`, `OURA_RING_USER_CODE`
4. Server automatically exchanges user code for access/refresh tokens on first run
5. Subsequent runs use refresh token to get new access tokens

**Critical**: If `tokens.json` is deleted, the OAuth2 flow must be repeated as user codes are single-use.

### Data Synchronization Notes

Different Oura Ring data types sync differently:

- Sleep data: Only syncs when user opens Oura app
- Activity and stress: Background sync without app interaction
- This affects data freshness for LLM queries

## Testing

- Test framework: pytest with pytest-asyncio and pytest-mock
- Tests inject mocked `httpx.AsyncClient` instances into `TokenManager` and `OuraRingClient` instead of patching module globals
- All async functions must be decorated with `@pytest.mark.asyncio`
- Test structure: `tests/` contains `test_auth.py`, `test_client.py`, and `test_server.py`
- Type checking: [ty](https://docs.astral.sh/ty/) runs in CI before tests; `make typecheck` must pass (warnings count as errors)

## Configuration

- **Server**: Name defined in `src/oura_ring_mcp/server.py`
- **API**: Base URL, endpoints, and timeouts in `src/oura_ring_mcp/config.py` and `src/oura_ring_mcp/endpoints.py`
- **Secrets**: All credentials loaded via `python-dotenv` from `.env` file, resolved once at startup by `load_settings()`
- **Token Storage**: Local `tokens.json` file (gitignored)

## MCP Client Configuration

Claude Desktop setup example:

```json
{
  "mcpServers": {
    "oura-ring": {
      "command": "/Users/<username>/.local/bin/uv",
      "args": ["--directory", "/path/to/oura-ring-mcp-server", "run", "oura-ring-mcp"]
    }
  }
}
```
