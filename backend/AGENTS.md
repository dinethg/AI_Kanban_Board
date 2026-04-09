# Backend Overview

This folder contains the FastAPI backend that now serves the static site and exposes Kanban CRUD APIs backed by SQLite.

## Key pieces
- `pyproject.toml`: declares runtime dependencies plus `httpx`/`pytest` for the test suite; `uv install` pulls them in inside Docker.
- `app/main.py`: FastAPI app that builds Kanban CRUD APIs (GET `/kanban`, card CRUD, column rename), manages SQLite schema/seed data, and still serves `/hello` plus the exported frontend under `/`.
- `static/index.html`: placeholder HTML used for Part 2 proof-of-concept before the frontend is wired up.
- `tests/`: `pytest` suite (`tests/test_kanban.py`) uses FastAPI's `TestClient` to validate CRUD flows against a temporary SQLite file.
- `docs/kanban-schema.json`: canonical schema proposal (users/boards/columns/cards/ai_conversations) referenced in `docs/PLAN.md`.

## Development notes
- The Dockerfile installs `uv`, runs `uv install`, and exposes the `.venv/bin` path so `uvicorn backend.app.main:app` can start the server.
- The FastAPI app currently ensures the SQLite database is bootstrapped before handling any request and automatically seeds the default board/columns/cards schema even in tests.
- Future work will add AI connectivity, conversation history persistence, and endpoint expansion for structured outputs.