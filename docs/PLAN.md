# High level steps for project

## Part 1: Plan and documentation updates
- **Checklist**
  - Expand this document so every part lists explicit substeps, touched directories, required files, and the user approval gate (plan approved checkbox) before implementation.
  - Create `frontend/AGENTS.md` that summarizes the current Kanban demo, supporting utils/tests, and how its work links to the Docker/backend/storyboard.
  - Note where tests run (e.g., `npm run build`, `npm run test:unit`, Playwright/ backend `uvicorn` or `uv` commands, OpenRouter checks) so later phases can refer to them.
- **Tests**
  - Review the revamped plan text to ensure each Part references concrete commands/files and that the approval step is documented.
- **Success**
  - The plan lists actionable steps plus tests for all 10 phases, references the key directories, and includes an explicit "Plan approved" signal before code changes begin.

## Part 2: Scaffolding
- **Checklist**
  - Describe the Dockerfile/docker-compose or script-based flow that builds the FastAPI backend and the existing Next.js frontend, ensuring the backend can serve static assets from `frontend/.next`.
  - Document `backend/` startup scaffolding with a `/hello` route, static file mount, and SQLite initialization logic.
  - Add start/stop shell scripts under `scripts/` for macOS/Linux/Windows that install dependencies via `uv`, build both layers, and launch the containerized stack.
- **Tests**
  - List commands such as `scripts/start-mac.sh`, `docker build`, and `curl http://localhost:8000/hello` plus a static asset to prove the stack runs.
- **Success**
  - Docker image boots, backend serves `/hello` and static HTML, and the start/stop scripts wrap the lifecycle reliably.

## Part 3: Add in Frontend
- **Checklist**
  - Integrate the Next.js Kanban demo ([`frontend/src/app/page.tsx`](frontend/src/app/page.tsx), [`frontend/src/components/KanbanBoard.tsx`](frontend/src/components/KanbanBoard.tsx), etc.) so `npm run build` outputs into a directory that the backend serves.
  - Reference the Kanban data helpers (`frontend/src/lib/kanban.ts`, `createId`, `moveCard`) and mention the Vitest/Playwright suites that exercise the UI.
  - Explain how Vitest/Playwright runs fit into the plan (when to run `npm run test:unit`, `npm run test:e2e`) and where the build artifacts land.
- **Tests**
  - Document running `npm run build`, `npm run test:unit`, and `npm run test:e2e` (Playwright) as part of the validation checklist.
- **Success**
  - Static Kanban loads from backend-served assets and the plan references all relevant test commands.

## Part 4: Fake User Sign In
- **Checklist**
  - Define the login experience: first load shows a login form that accepts the hardcoded credentials (`user`/`password`) before revealing the Kanban, with logout clearing state.
  - Clarify how the backend recognizes authenticated requests (mock header/cookie check) even while persistence is local-only.
  - Call out where auth state lives in the frontend (likely top-level `page.tsx`/context) and how logout resets it.
- **Tests**
  - Mention verifying bad credentials keep a user on the login view, correct credentials reveal the Kanban, and logout returns to login.
- **Success**
  - Authentication gating exists, is documented, and tests cover login/logout flows.

## Part 5: Database Modeling
- **Checklist**
  - Draft an SQLite schema for boards, columns, cards, and conversation history; save the JSON representation in `docs/kanban-schema.json`.
  - Explain how the schema supports the single-board-per-user MVP now while leaving room for more users later.
  - Describe how the schema gets initialized and how migrations (if any) are tracked.
- **Tests**
  - Outline schema validation steps (e.g., create sample INSERT fixtures or JSON dumps to confirm coverage) before implementation.
- **Success**
  - Schema documentation exists at `docs/kanban-schema.json`, is referenced from this plan, and you’ve approved it before coding.

## Part 6: Backend
- **Checklist**
  - Add FastAPI CRUD routes (`GET /kanban`, `POST /kanban`, `PATCH`, etc.) that align to the schema and persist to SQLite, ensuring the DB file is created when missing.
  - Include data models or raw SQL statements that reference the schema stored in `docs/kanban-schema.json`.
  - Set up backend unit tests (e.g., under `backend/tests/`) covering CRUD behavior and DB creation.
- **Tests**
  - Plan TestClient suites that call each endpoint and assert persistence plus automatic DB creation.
- **Success**
  - Routes persist Kanban state, new DB initializes on demand, and tests are scoped in the plan.

## Part 7: Frontend + Backend
- **Checklist**
  - Replace the in-memory Kanban state with API calls (using helpers in `frontend/src/lib/kanban.ts`) that pass auth metadata from Part 4.
  - Detail how create/update/delete actions propagate to the backend and how the UI updates after persistence.
  - Reference where these integrations live (components/services) in `frontend/AGENTS.md`.
  - Describe each endpoint (`GET /kanban`, `/kanban/cards`, `/kanban/columns`) the frontend now calls and how the UI consumes the responses.
- **Tests**
  - Outline integration tests (Playwright or React Testing Library + `msw`) covering CRUD flows hitting the backend and verifying UI updates.
- **Success**
  - Frontend reflects persisted state via the new API calls, the endpoints are documented in `frontend/AGENTS.md`, and mocks/tests cover the mapped flows.

## Part 8: AI Connectivity
- **Checklist**
  - Describe the backend call to OpenRouter (`openai/gpt-oss-120b`) using the `OPENROUTER_API_KEY` stored in `.env`.
  - Specify the `/ai/test` endpoint that sends a simple question (e.g., "2+2") and returns the response.
  - Explain how the call will be wired into the backend, including environment loading and error handling.
- **Tests**
  - Document testing the AI endpoint by hitting `/ai/test` and asserting the response shape contains the expected "4" or equivalent structure.
- **Success**
  - AI connectivity test endpoint is described and ready for implementation.

## Part 9: Structured Outputs
- **Checklist**
  - Detail how the backend packages Kanban JSON plus conversation history and user prompts into the OpenRouter request.
  - Define the structured output schema (response text + optional Kanban updates) and explain how updates are applied.
  - Mention logging/validation steps for the AI output before mutating the Kanban.
- **Tests**
  - Plan mocks for structured AI responses to ensure parsed updates mutate the Kanban as expected.
- **Success**
  - Plan captures the structured response schema and tests for applying updates atomically.

## Part 10: AI Chat Sidebar
- **Checklist**
  - Layout the AI sidebar UI inside `frontend/src/components` with the prescribed color palette (`#ecad0a`, `#209dd7`, `#753991`, `#032147`, `#888888`).
  - Ensure it sends prompts + current Kanban JSON to the backend and refreshes the board when structured output contains edits.
  - Describe how chat history is displayed and stored locally for the session.
- **Tests**
  - Document manual or automated tests that submit a chat message and confirm both the AI reply and Kanban refresh.
- **Success**
  - Sidebar chat works, updates board when AI requests changes, and the plan includes the verification steps.

## Frontend AGENTS.md
- **Checklist**
  - Draft `frontend/AGENTS.md` to describe the Next.js stack, Kanban components (`KanbanBoard.tsx`, `KanbanColumn.tsx`, `NewCardForm.tsx`), `lib/kanban.ts` helpers/tests, and Playwright/Vitest scripts.
  - Note where tests live (`package.json` scripts) and where remaining work (Part 10 sidebar) will reside.
- **Tests**
  - Verify the AGENTS file matches the current frontend and is referenced from Parts 3, 7, and 10.
- **Success**
  - `frontend/AGENTS.md` mirrors the frontend context, lists key files, and ties to the roadmap.

θReminder: Please review and approve this plan before we begin coding.