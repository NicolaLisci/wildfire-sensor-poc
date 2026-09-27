.PHONY: install test ui-install ui-build ui-dev run fetch-osm

install:
	uv venv .venv && uv pip install -e ".[dev]"

test:
	.venv/bin/pytest -q

ui-install:
	cd ui && npm ci

ui-build:
	cd ui && npm run build

ui-dev:
	cd ui && npm run dev

run:
	.venv/bin/uvicorn simulation.api.server:app --reload --port 8000

fetch-osm:
	.venv/bin/python scripts/fetch_osm_sibiri.py
