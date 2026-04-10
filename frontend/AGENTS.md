## Frontend AGENTS

### Purpose
- Hosts the Next.js MVP that renders the Kanban board, handles drag-and-drop, column renaming, card CRUD, and the new AI sidebar described in `docs/PLAN.md`.
- Serves as the UI layer for the single-board-per-user MVP, with a future login gate plus the AI chat sidebar that shares the prescribed palette and syncs with the backend.

- `src/app/page.tsx`: App router entry that currently mounts `<KanbanBoard />` and will later gate the board behind the hardcoded `user`/`password` flow.
- `src/components/KanbanBoard.tsx`: Orchestrates DnD (`@dnd-kit/core`, `@dnd-kit/sortable`), column rendering, drag overlays, and card actions. It calls `/kanban` to hydrate the board and posts/paches card/column changes through the backend REST endpoints. It delegates to:
  - `KanbanColumn.tsx` for each column’s header, rename input, and card container (using `SortableContext`).
  - `KanbanCard.tsx` for individual card display/removal controls.
  - `KanbanCardPreview.tsx` for the drag overlay preview.
  - `NewCardForm.tsx` for adding cards through the board UI.
- `src/lib/kanban.ts`: Declares the Kanban shape (cards, columns, board), helpers (`moveCard`, `createId`, initial data), and helpers that translate between the board shape and the backend API payloads so the AI sidebar can send the current state.
- `src/components/AIChatSidebar.tsx`: Renders the AI chat panel using the accent palette, stores chat history in `sessionStorage`, posts prompts plus the serialized board (`/ai/structured`), refreshes the board when the backend returns structured updates, and surfaces response/error text inside the sidebar.
- `src/lib/kanban.test.ts`: Vitest unit tests that cover helper logic (card movement, column updates).
- `tests/kanban.spec.ts`: Playwright scenario exercising the board (render, add card, drag interactions) against `npm run dev`.
- `test/setup.ts`, `vitest.d.ts`: Vitest configuration helpers referenced from `vitest.config.ts`.
- `globals.css`, `tailwind.config.*`, `postcss.config.mjs`: Provide Tailwind v4 styling and expose the color palette (`#ecad0a`, `#209dd7`, `#753991`, `#032147`, `#888888`) used across the UI.

### Tooling & Scripts
- `package.json` scripts:
  - `dev`, `build`, `start`, `lint`, `test`, `test:unit`, `test:e2e`, `test:all`.
  - Tests rely on Vitest (`vitest.config.ts`) for units and Playwright (`playwright.config.ts`) for e2e.
- `next.config.ts`: Left as a placeholder but kept for future backend/static integration.
- `tsconfig.json`: Declares `@/*` path aliases shared with backend.

### Tests & Quality
- Unit tests (`npm run test:unit`) validate `moveCard`/helper behavior and `KanbanBoard` now mocks fetch (`vitest` global) while exercising rename, add, and delete flows.
- Playwright suite (`npm run test:e2e`) ensures the board can be manipulated end-to-end.
- Linting (`npm run lint`) uses the Next.js ESLint preset defined in `eslint.config.mjs`.

### Upcoming Work (referenced from docs/PLAN.md)
- Part 3–7: Build artifacts will be exported and served by the FastAPI backend; API integration will replace in-memory data.
- Part 4: Login gate will be introduced before rendering this board and the logout path should reset shared auth state (likely in `page.tsx`).
- Part 8–10: The AI sidebar now lives in `AIChatSidebar.tsx`, uses the palette from the AGENTS document, and pipes prompts/board JSON to the backend `/ai/structured` endpoint; future work can add automated tests that send a chat message and confirm the board refresh.

### Notes
- Keep this document in sync with future frontend work and mention it when expanding the roadmap so other agents can quickly orient themselves.
