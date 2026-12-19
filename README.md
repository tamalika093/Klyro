# Klyro (Memo platform)

Failure-aware shared engineering memory for AI coding agents.

**Klyro** is the website/UI name. The repository and FastAPI backend are still named **Memo** for engineering history and API stability. Klyro helps coding agents remember what failed, reuse what worked, and continue engineering work across sessions. It stores shared engineering memories in Geniffy and uses a deterministic intelligence layer to recommend what to avoid and what to try.

## Core Idea

- **Agent A** records a failed attempt or a verified fix (with evidence).
- **Memo** stores the memory in the configured Geniffy space.
- **Agent B** (new session/agent) analyzes the same problem and gets evidence-backed guidance.

## Architecture

- **Frontend:** React + TypeScript + Vite (`frontend/`)
- **Backend:** FastAPI + Pydantic (`backend/`)
- **Shared memory source of truth:** Geniffy (via backend integration)
- **Supporting local data:** SQLite reserved for application/evaluation metadata (not used as memory source of truth)
- **Intelligence:** deterministic scoring/ranking in `backend/app/services/intelligence_service.py`

```text
Frontend (React) -> FastAPI API -> MemoryService -> Geniffy (shared project space)
                               -> IntelligenceService -> ranked avoid/try/review/conflicts
```

## Repository Structure

```text
backend/    FastAPI app, services, schemas, tests
frontend/   React UI (Vite)
docs/       API contract and demo script
.env.example
```

## Prerequisites

- Python 3.11+ (project venv currently uses Python 3.14)
- Node.js 18+ / npm
- A Geniffy API key for live shared-memory integration

## Backend Setup

Open PowerShell in `backend/`:

```powershell
python -m venv ..\.venv
..\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item ..\.env.example .env
```

Set backend environment values in `backend/.env` (or root `.env` loaded by settings):

```env
APP_NAME=Klyro API
APP_ENV=development
DEBUG=false\nDATABASE_PATH=data/klyro.db\nAUTH_SECRET=<generate-a-long-random-secret>
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
GENIFFY_API_KEY=<your-geniffy-api-key>
GENIFFY_SPACE=memo_shared_project
```

Run backend:

```powershell
..\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload
```

Backend URLs:
- API: http://127.0.0.1:8000
- Docs: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/health

## Frontend Setup

Open PowerShell in `frontend/`:

```powershell
npm install
Copy-Item .env.example .env
npm run dev
```

Frontend env (`frontend/.env`):

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Frontend URL: http://localhost:5173

On this Windows machine, the native Rollup binary is blocked by Application Control policy. The frontend is configured with `@rollup/wasm-node` through a package override so `npm run dev` and `npm run build` work without that native binary.

Standalone TypeScript check:

```powershell
npx tsc -b --noEmit
```

## Tests / Build

Backend tests (from `backend/`):

```powershell
..\.venv\Scripts\Activate.ps1
python -m pytest -v
```

Frontend build (from `frontend/`):

```powershell
npm run build
```

## Key API Endpoints

- `GET /health`
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `GET /api/v1/auth/projects`
- `POST /api/v1/auth/projects`
- `POST /api/v1/auth/projects/join`
- `GET /api/v1/memory/briefing`
- `GET /api/v1/memory/context`
- `POST /api/v1/memories`
- `GET /api/v1/memories`
- `GET /api/v1/memories/{memory_id}`
- `PATCH /api/v1/memories/{memory_id}`
- `POST /api/v1/memories/{memory_id}/correct`
- `POST /api/v1/intelligence/analyze`
- `GET /api/v1/intelligence/health`

See `docs/API_CONTRACT.md` for request/response details.

## Features (Current)

- Structured memory CRUD backed by Geniffy
- Start-of-session briefing and "What do you remember?" context view
- Memory types: failed attempt, verified solution, architecture decision, project constraint, regression, session handoff
- Handoff form with **Done / Next / Broken**
- Evidence-backed verified solution validation
- Geniffy `correct()` action when a fix stops working
- Deterministic failure intelligence (avoid/try/review/conflicts)
- Demo counter: 2 steps saved against the scripted no-memory baseline
- Frontend workspace: briefing, search, memory explorer, create/details, handoffs, settings, intelligence analysis
- Configurable API base URL and CORS\n- Email/password accounts, signed bearer tokens, project creation and invitation-code joining\n- Project membership checks on all memory and intelligence operations

## Where Geniffy is used

- `backend/app/integrations/geniffy/client.py`: server-side client and shared-space access.
- `backend/app/services/memory_service.py`: save, retrieve, briefing, context and `correct()` operations.
- `backend/app/services/intelligence_service.py`: retrieves candidate memories before recommending avoid/try.
- `backend/app/routes/memory.py`: briefing/context API.
- `backend/app/routes/memories.py`: memory CRUD and correction API.
- `frontend/src/pages/Briefing.tsx`: "What do you remember?" view.
- `frontend/src/pages/FailureIntelligence.tsx`: Agent B retrieve-before-fix flow and demo counter.
- `docs/AGENT_SETUP.md`: per-teammate space-limited keys, MCP/plugin setup, Review and session protocol.
- `docs/DEMO_SCRIPT.md`: save → return → retrieve → continue demo.

The account key never reaches the browser. Agents use keys limited to the shared project space.

## Workspace Accounts (Phase 1)

1. Register at the frontend with a name, email and password (minimum 10 characters).
2. Sign in; create a project or join one using its invitation code.
3. The project owner shares the invitation code with teammates. Members see only projects they belong to.
4. Agent memory writes, lists, briefing, context and intelligence analysis require an authenticated project membership.

The backend stores users, projects and memberships in SQLite (`DATABASE_PATH`). Geniffy remains the only memory source of truth. Access tokens are held in browser local storage in this initial frontend implementation; use HTTPS and treat XSS prevention as essential. The `/api/v1/auth` endpoints provide registration, login, current-user and project operations. API clients must send `Authorization: Bearer <access_token>`.

Set `AUTH_SECRET` to a cryptographically random secret of at least 32 bytes in production. Never use the development fallback in a deployed environment. Back up the SQLite database or configure a persistent disk for production; an ephemeral filesystem will lose account and membership records on redeploy.

## Security Notes

- `GENIFFY_API_KEY` is server-side only; never expose it in frontend code.
- Do not commit `.env` files.
- Frontend uses only `VITE_API_BASE_URL`.

## Known Limitations / Submission Notes

- Live Geniffy-backed end-to-end verification depends on a valid local `GENIFFY_API_KEY` and network access.
- Geniffy Skills → Review must be enabled in the Geniffy web app; it is not toggled from this repository.
- The "2 steps saved" counter is a scripted scenario baseline, not live telemetry.
- Intelligence confidence is a heuristic score (0-1), not a probability guarantee.
- Semantic retrieval is bounded by Geniffy search/list behavior; the service deduplicates and filters results.
- Production deployment is not claimed unless actually deployed. Email verification, password reset, login rate limiting, and an HttpOnly-cookie session flow remain production-hardening work.
