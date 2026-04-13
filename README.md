## Project Management MVP

### Background

This project was created as part of understading AGENT.md driven vide-code to create a kanban board with an AI assistent that can drive the board. Behind the scenes the AI chat is driven by Open Router  to connect to openai/gpt-oss-120b. User sign in and persistence via SQLLite  is created.

### Project

This repo is a Next.js Kanban frontend and FastAPI backend so you can run the single-board, AI-assisted planning MVP locally (i.e., Part 1-10 from `docs/PLAN.md`).

### Tech stack

- **Frontend:** Next.js with Vitest + Playwright for tests, Tailwind-based styling, DnD-kit for drag & drop.
- **Backend:** Python FastAPI serving `/kanban` CRUD routes, `/ai/*` helpers wired to OpenRouter, SQLite persistence, and static assets from the Next.js build.
- **Dev tooling:** `uv` for Python dependency management inside Docker, Node/npm for the frontend, and start/stop scripts that build and run the Docker image with the required env.

### Prerequisites

1. Node.js 20+ and npm/yarn.
2. Python ≥3.12 (or the version in `backend/pyproject.toml`) and `pip`.
3. Docker (for the containerized start scripts).
4. A `.env` file at the repo root containing `OPENROUTER_API_KEY=…`.

### Getting started

1. **Install frontend deps**  
   ```bash
   cd frontend
   npm install
   ```

2. **Create a Python venv and install backend deps**  
   ```bash
   python -m venv .venv
   ./.venv/bin/pip install fastapi uvicorn[standard] python-dotenv httpx pytest
   ```

3. **Populate `.env`** with API key

4. **Run backend tests (optional)**
   ```bash
   ./.venv/bin/python -m pytest backend/tests
   ```

5. **Run frontend unit tests (optional)**
   ```bash
   cd frontend
   npm run test:unit
   ```

6. **Start everything via Docker (uses `.env` automatically)**
   ```bash
   scripts/start-mac.sh   # or start-linux.sh / start-windows.ps1
   ```

7. **Stop the container**
   ```bash
   scripts/stop-mac.sh    # or corresponding stop script
   ```

### Useful commands

- `npm run dev` / `npm run build` / `npm run start` (frontend).  
- `scripts/start-*.sh` (build+run container), `scripts/stop-*.sh` (cleanup).  
- `./.venv/bin/python -m pytest backend/tests` and `npm run test:unit`.
