# Klyro Demo Script (Agent A → Agent B)

## Goal

Show the four required steps: **save → return → retrieve → continue**. Agent A saves failed fixes and the verified fix. A fresh agent in a different tool retrieves the briefing, skips both dead ends, applies the fix, and leaves a handoff.

## Setup

- Backend running: `cd backend; ..\.venv\Scripts\Activate.ps1; python -m uvicorn app.main:app --reload`
- Frontend running: `cd frontend; npm run dev`
- Backend `.env` has `GENIFFY_API_KEY` and `GENIFFY_SPACE=memo_shared_project` (do not show secrets).
- Agent A and Agent B each have a key limited to that same space. See `docs/AGENT_SETUP.md`.
- Geniffy Skills → Review has **Approve before agents use them** enabled for the team space.

## Demo flow

### 1. Agent A hits the bug and saves two dead ends

In Agent A's tool (e.g. OpenCode), call `briefing()` first with:

> FastAPI endpoint returns 404 because of router prefix

Try and fail:

1. `/api/memory` prefix → HTTP 404.
2. Registering the router twice → HTTP 404.

Save each as **Failed attempt** in Klyro, with exact error text and evidence.

### 2. Agent A finds and saves the verified fix

Fix the prefix to `/api/v1/memories`, rerun the route tests, then save a **Verified solution** with status `verified` and at least one evidence item.

### 3. Agent A leaves a handoff

Create a **Session handoff** with exactly:

- **Done:** correct router prefix applied and verified.
- **Next:** fresh agent should confirm the endpoint returns 200.
- **Broken:** old `/api/memory` and double-registration approaches still return 404.

### 4. Fresh Agent B returns in a different tool

Start Agent B in a different tool (Claude Code, Cursor, Codex, or another OpenCode session). Use its own space-limited key.

Agent B must:

1. Call `briefing()` first with the same task cue. In the UI, open **What do you remember?** and load the briefing.
2. Open **Failure intelligence**, enter the same problem, and click **Analyze problem**.
3. Confirm **Avoid** shows both dead ends and **Try** shows only the evidence-backed verified solution.

### 5. Continue and show the number

Apply the recommended fix without retrying the dead ends. In **Failure intelligence**, point to the counter:

> **2 steps saved** — 4 steps without memory vs 2 steps with memory.

Explain that the baseline is the scripted Agent A path from this document, not live telemetry.

### 6. Optional correction demo

If the fix later stops working, open the verified memory and click **Correct this memory**. This calls Geniffy `correct()` and marks the record rejected, so the next agent does not follow stale guidance.

## Expected result

- Save: Agent A's failures, fix and handoff are in Geniffy.
- Return: Agent B starts in a different tool with a different key.
- Retrieve: briefing and analysis return the saved memories.
- Continue: Agent B skips both dead ends and applies the verified fix.
- Counter: 2 steps saved.
- Correction: stale fix can be corrected and rejected.

## Notes

- Confidence is a deterministic heuristic, not a guaranteed probability.
- Unverified solutions are never automatic **Try** recommendations.
- If Geniffy is unavailable, the UI and API return explicit errors, not fake empty success.
