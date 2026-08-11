# Deployment Guide — MVP

Matches `plan.md` §4 (tech stack) and §9 step 7 (deploy). This is a
single-process FastAPI app with SQLite as a local cache file — no
containerization or managed DB needed at this scale.

## 1. Prerequisites

- Python 3.11+
- A GitHub Personal Access Token (no special scopes needed — public repo
  read access is available unauthenticated; the PAT exists purely to raise
  the rate limit from 60/hr to 5000/hr, per `plan.md` §11)

## 2. Local Setup

```bash
git clone <repo-url> RepoLens
cd RepoLens

# backend
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# environment
cp ../.env.example .env
# edit .env and set GITHUB_TOKEN=ghp_xxxxxxxxxxxx

# run
uvicorn main:app --reload --port 8000
```

Frontend is served as static files by FastAPI itself (per `plan.md` §4/§8) —
no separate frontend build or dev server needed. Visit `http://localhost:8000`.

## 3. Environment Variables

| Variable | Required | Purpose |
|---|---|---|
| `GITHUB_TOKEN` | Yes | Server-side only, never sent to client. Raises GitHub API rate limit to 5000/hr. |

## 4. Verifying the Setup

1. `GET http://localhost:8000/api/health` → should return a liveness OK
   response.
2. `GET http://localhost:8000/api/analyze?username=<your-github-username>` →
   should return the full JSON shape documented in `plan.md` §6 within a few
   seconds.
3. Confirm `cache.db` (SQLite file) gets created in `backend/` after the
   first request, and that a second identical request is noticeably faster
   (served from cache per `plan.md` §7).

## 5. Production Deployment Options

Per `plan.md` §9 step 7 — no Docker/Postgres needed for MVP scale. Pick
whichever is easiest for a free/cheap always-on Python process:

| Platform | Notes |
|---|---|
| **Render** | Free-tier web service, point it at `uvicorn main:app --host 0.0.0.0 --port $PORT`. SQLite file persists on disk between requests but note free-tier disks may not persist across redeploys — acceptable since this is only a cache, not source-of-truth data. |
| **Railway** | Similar to Render, simple `Procfile`/start-command deploy. |
| **Fly.io** | Slightly more setup (a `fly.toml`), but gives a small persistent volume if you want the SQLite cache to survive restarts. |
| **Small VM (e.g. free-tier cloud VM)** | Most control, requires manual process management (e.g. `systemd` unit or `tmux`/`screen`) — reasonable if already comfortable with basic Linux ops. |

Any of these satisfy the MVP goal of "single small VM or free-tier platform
that can run `uvicorn main:app`" from `plan.md` §9.

## 6. Post-Deploy Checklist

- [ ] `GITHUB_TOKEN` set as an environment variable/secret on the platform
      (never committed to the repo — confirm `.env` is gitignored)
- [ ] `/api/health` reachable at the public URL
- [ ] One real smoke-test analysis run against the deployed URL, not just
      localhost
- [ ] Rate-limit-exceeded path manually triggered once (e.g. by temporarily
      using no token) to confirm the graceful error message from
      `product_requirements.md` §7 actually shows, not a raw GitHub 403

## 7. What's Deliberately Not Here

No Docker, no Kubernetes, no CI/CD pipeline description, no Postgres
migration steps — all explicitly deferred per `plan.md` §10 until there's
real concurrent traffic to justify the added operational complexity.
