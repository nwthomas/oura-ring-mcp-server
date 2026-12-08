.PHONY: nuke run sync install i test typecheck venv

nuke:
	uv cache clean

run:
	uv run oura-ring-mcp

sync install i:
	uv sync --reinstall

test:
	# NOTE: make venv, make sync, and source .venv/bin/activate must be run before this command
	uv run pytest

typecheck:
	uv run ty check

venv:
	# NOTE: source .venv/bin/activate must be run manually after this command
	uv venv