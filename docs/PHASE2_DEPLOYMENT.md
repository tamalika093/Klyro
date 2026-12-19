# Klyro Phase 2 deployment checklist

## Before deployment
- [ ] Push the complete Phase 2 repository to GitHub.
- [ ] Confirm `backend/.env` and all real keys are ignored by Git.
- [ ] Confirm the Geniffy shared space and Review capability are configured.
- [ ] Keep the Geniffy API key in Render only.

## Render backend
- [ ] Create a Blueprint from `render.yaml`.
- [ ] Use the Starter instance configured by the blueprint; it has a persistent disk mounted at `/var/data`.
- [ ] Set `CORS_ORIGINS` to the exact HTTPS Vercel origin.
- [ ] Set `GENIFFY_API_KEY` and confirm `GENIFFY_SPACE`.
- [ ] Let Render generate `AUTH_SECRET`; do not replace it with a short or reused password.
- [ ] Wait for deployment and check `/health` and `/ready`.

## Vercel frontend
- [ ] Import the same repository.
- [ ] Set Root Directory to `frontend`.
- [ ] Set `VITE_API_BASE_URL` to the Render backend URL, without a trailing slash.
- [ ] Deploy and update Render `CORS_ORIGINS` to the final Vercel domain.

## Two-account acceptance test
- [ ] Account A registers, creates a project, and records a failed attempt plus a verified solution with evidence.
- [ ] Account B registers in a separate browser session and joins using the invite code.
- [ ] Start a fresh Agent B session and analyze the same issue.
- [ ] Verify the failed attempt is recommended under Avoid and the verified solution under Try.
- [ ] Verify evidence is visible and recommendations point to the right memories.
- [ ] Verify a non-member cannot access project memories.
- [ ] Capture the actual result; do not claim success before this test passes.

## Honest status
Local syntax checks do not replace backend tests, a live Geniffy request, or the two-account deployed acceptance test. Record each of those separately.
