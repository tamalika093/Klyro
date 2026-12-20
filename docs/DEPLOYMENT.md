# Klyro deployment checklist

## Before deployment
- [ ] Push the complete repository to GitHub.
- [ ] Confirm `backend/.env` and all real keys are ignored by Git.
- [ ] Confirm the Geniffy shared space and Review capability are configured.
- [ ] Keep the Geniffy API key in Render only.

## Render backend
- [ ] Use the Starter web-service plan configured in render.yaml.
- [ ] Confirm the persistent disk is mounted at /var/data.

## Vercel frontend
- [ ] Set Root Directory to frontend.
- [ ] Keep vercel.json inside frontend/.
- [ ] Set VITE_API_BASE_URL to the deployed Render backend URL.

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
