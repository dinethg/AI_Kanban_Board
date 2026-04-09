# Backend Overview

This folder contains the FastAPI backend that will serve the static site and later the Kanban/AI APIs.

## Key pieces
- `pyproject.toml`: declares the Python dependencies (`fastapi`, `uvicorn[standard]`, `python-dotenv`) that `uv install` pulls in inside Docker.
- `app/main.py`: FastAPI app that mounts `/static`, serves `static/index.html`, and exposes `/hello` for quick health checks.
- `static/index.html`: placeholder HTML used for Part 2 proof-of-concept before the frontend is wired up.

## Development notes
- The Dockerfile installs `uv`, runs `uv install`, and exposes the `.venv/bin` path so `uvicorn backend.app.main:app` can start the server.
- Future work will add AI/API routes, database wiring, and any CLI helpers that rely on this structured entrypoint.