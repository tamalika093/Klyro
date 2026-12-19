# KLYRO frontend

React + TypeScript + Vite. Talks only to the FastAPI backend; it stores no memories and holds no secrets.

```bash
cp .env.example .env     # set VITE_API_BASE_URL if the backend is not on 127.0.0.1:8000
npm install
npm run dev              # http://localhost:5173
npm run build            # type-checks, then builds to dist/
```

Place this folder next to `backend/` in the project root as `frontend/`.

## What is built (all six phases' screens)

| Route | Screen |
| --- | --- |
| `/` | Intelligence workspace: query box, results grouped as failed approaches, verified solutions, engineering context, continuation |
| `/memories` | Memory explorer: search, type/status/project filters |
| `/memories/new` | Create memory: form adapts to the selected type |
| `/memories/:id` | Memory details, status update (PATCH), related records |
| `/search` | Search (same grouped results, URL `?q=`) |
| `/failures` | Failure intelligence: failed attempts and regressions by project and tag |
| `/handoffs` | Agent handoffs from `session_handoff` memories |
| `/settings` | Backend base URL and `/health` |

## Assumptions to verify against the backend

This was built from the brief, without access to `backend/docs/API_CONTRACT.md`, `schemas/memory.py` or Swagger. Check these before integration:

1. **List response shape.** `getMemories` accepts a bare array or one of `items`, `results`, `memories`, `data`. Anything else shows an "Unexpected response" error.
2. **Filters.** Only `query` is sent to the backend. Type, status and project filter the loaded records in the browser. If the backend adds filter params or pagination, update `src/api/memories.ts`.
3. **PATCH body.** Status changes send `{ "status": "<value>" }` only.
4. **`evidence` and `tags`** are sent as arrays of strings. Optional fields (`project`, `agent_id`, `session_id`) are omitted when empty.
5. **Form to schema.** Each answer in the create form becomes a `## Question` section inside `content`; the details and handoff pages parse those headings back out. Content without headings still displays as plain text.
6. **CORS.** The backend must allow the frontend origin (`http://localhost:5173`).

## Layout

`src/api` client and typed calls · `src/types/memory.ts` · `src/utils/memoryMeta.ts` type metadata and form prompts · `src/components` · `src/pages` · `src/styles/index.css` design tokens and styles.

Design tokens live at the top of `index.css`. Colour carries meaning: red for failures (hatched rail), green for verified (solid rail), amber for continuation, focus and the primary action.
