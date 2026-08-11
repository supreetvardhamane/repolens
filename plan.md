# RepoLens — GitHub Repository Intelligence Platform MVP Plan

## 0. Scope Decision (read this first)

The original spec has 11 features (scoring, resume analysis, project recommendations,
tech-gap analysis, recruiter mode, chrome extension, GitHub Action, etc.). Building all
of that first means shipping nothing. This plan cuts it down to **one feature, done well**:

> Enter a GitHub username → get a Developer Score + per-repo breakdown + actionable
> "what's wrong with this repo" feedback.

Everything else (AI project recommendations, resume-worthiness AI, gap analysis,
recruiter mode, browser extension, GitHub Action, code review bot) is explicitly
**out of scope** for MVP and listed in §10 as backlog. No LLM calls are required to
ship v1 — scoring is rule-based/heuristic. An LLM step can be bolted on later for
qualitative suggestions without touching the core pipeline.

**Non-goals for MVP:** no auth/login, no multi-user accounts, no Docker, no
Postgres, no background job queue, no issue/PR mining, no recommendation engine.

**Supporting docs:** this plan covers the *build*. Design/product reasoning
that's too detailed to keep inline lives in `docs/` — most importantly
`docs/scoring_algorithm.md`, which is the canonical, versioned spec for every
weight and threshold in §3.2–§3.7 below. If `scoring.py` and that doc ever
disagree, the doc wins and the code is the bug. See `docs/` for the full set:
product requirements, user stories, competitive analysis, deployment guide,
AI architecture (deferred), and interview prep.

---

## 1. Project Overview

A single-page tool where a user types a GitHub username and gets back:

- A **Developer Score** (0–100), with sub-scores per repo
- A per-repository breakdown: structure, README quality, commit message quality,
  basic activity stats
- Plain-language flags ("no README", "no tests folder", "commit messages are low
  effort", "inactive for 8 months")

## 2. Problem Statement

Students have GitHub profiles but no way to know if they're actually resume-ready.
Existing tools (like `github-readme-stats`) show raw numbers (stars, commits) with
no judgment. This tool adds a scoring layer with concrete, fixable feedback.

## 3. MVP Feature Set

### 3.1 Profile Fetch
Input: GitHub username.
Fetch via GitHub REST API:
- User: name, bio, followers, following, public repo count, account created date
- Repos: name, description, language, stars, forks, size, created_at, pushed_at,
  has_readme (via contents API), default_branch

### 3.2 Per-Repo Structure Score
Fetch root tree (`GET /repos/{owner}/{repo}/contents`) — one call, no deep recursion
for MVP. Heuristics:

| Signal | Points |
|---|---|
| Has `src/` or clear module folder (not everything in root) | +25 |
| Has a tests folder (`tests/`, `test/`, `__tests__`) | +20 |
| Has `.gitignore` | +10 |
| Has a dependency manifest (`requirements.txt`, `package.json`, `pyproject.toml`, etc.) | +15 |
| Root isn't cluttered (≤8 top-level items) | +15 |
| Has LICENSE | +15 |

Score capped at 100.

### 3.3 README Score
Fetch README raw content (`GET /repos/{owner}/{repo}/readme`). Regex/keyword-match
for section presence — no LLM needed:

| Section detected via headings/keywords | Points |
|---|---|
| Title + description (non-empty first ~200 chars) | +15 |
| Installation / Setup instructions | +15 |
| Usage / How to run | +15 |
| Tech stack mentioned | +15 |
| Screenshots/images (`![...]` markdown) | +15 |
| Features list | +10 |
| License/Contributing section | +5 |
| Length sanity (>300 chars, not a stub) | +10 |

Missing sections are returned as a list so the UI can show "Missing: Screenshots,
Tech stack".

### 3.4 Commit Quality Score
Fetch last ~30 commits per repo (`GET /repos/{owner}/{repo}/commits?per_page=30`).
Heuristic, not AI:
- Penalize messages matching `^(fix|update|changes?|wip|asdf|test)$` (case-insensitive,
  after stripping punctuation) — these count as "low effort"
- Reward messages >25 chars that contain a verb-first pattern (`Add`, `Implement`,
  `Fix`, `Refactor`, `Optimize`, `Remove`...)
- Score = `100 - (low_effort_count / total_count * 100)`, floor 0

### 3.5 Activity Score
From `pushed_at` and commit dates already fetched:
- Days since last push → recency band (Active <30d, Cooling 30–180d, Stale >180d)
- Commit frequency over the fetched window → rough commits/month estimate
- No separate API calls beyond what §3.4 already fetched

### 3.6 Repo Score (aggregate)
```
repo_score = 0.30*structure + 0.30*readme + 0.25*commit_quality + 0.15*activity
```
Full detection rules, regexes, thresholds, and edge-case handling (empty
repos, zero-commit repos, weight renormalization) live in
`docs/scoring_algorithm.md` — this section is the summary, that doc is the spec.

### 3.7 Developer Score (aggregate)
Average of the **top N repos by score** (N=5, or all repos if fewer) rather than
all repos — so one abandoned fork doesn't tank the score. Plus small bonuses:
- +5 if account age > 1 year
- +5 if ≥3 repos score above 70

Capped at 100.

### 3.8 Output UI
Single page:
- Username input → loading state → results
- Developer Score as a big number + radial/bar breakdown
- Scrollable list of repo cards, each expandable to show missing-README items and
  flagged low-effort commit messages

---

## 4. Tech Stack (lightweight, no build step)

| Layer | Choice | Why |
|---|---|---|
| Backend | **Python + FastAPI** | async, minimal boilerplate, good for I/O-bound GitHub API calls |
| HTTP client | `httpx` (async) | concurrent repo fetches without threads |
| Storage | **SQLite via stdlib `sqlite3`** | zero setup, file-based, no ORM overhead — this is a cache, not a real DB problem yet |
| Frontend | **Vanilla HTML/CSS/JS** | no npm/build/bundler; single `index.html` + `app.js`, served as static files by FastAPI |
| Auth to GitHub | Personal Access Token in `.env`, server-side only | raises rate limit from 60/hr to 5000/hr; never exposed to client |

No Docker, no Postgres, no React, no Tailwind build pipeline for MVP. All of these
are easy to bolt on later once the core scoring logic is proven.

---

## 5. Architecture

```
Browser (index.html + app.js)
        |
        |  fetch('/api/analyze?username=...')
        v
FastAPI app (main.py)
        |
        |-- github_client.py  --> GitHub REST API (httpx, async, PAT auth)
        |-- scoring.py        --> pure functions, no I/O, easily unit-testable
        |-- cache.py          --> sqlite3, cache raw GitHub responses ~1hr
        v
   sqlite3 file (cache.db)
```

Single process, single request → response cycle. No background workers, no queue.

---

## 6. API Design

### `GET /api/analyze?username={username}`
Synchronous (no job polling for MVP — a full analysis of ~10 repos should complete
in a few seconds with concurrent `httpx` requests). Returns:

```json
{
  "username": "supreet-vardhamane",
  "developer_score": 78,
  "profile": {
    "followers": 12,
    "public_repos": 25,
    "account_age_days": 640
  },
  "repos": [
    {
      "name": "net-orbit",
      "repo_score": 82,
      "structure_score": 90,
      "readme_score": 78,
      "commit_quality_score": 70,
      "activity_score": 85,
      "missing_readme_sections": ["Screenshots", "Deployment link"],
      "low_effort_commits": ["fix", "update", "wip"],
      "last_pushed": "2026-06-01T00:00:00Z"
    }
  ]
}
```

### `GET /api/health`
Simple liveness check, useful once deployed.

That's it — two endpoints for MVP.

---

## 7. SQLite Schema (cache only, not a full data model yet)

```sql
CREATE TABLE cache (
    cache_key TEXT PRIMARY KEY,      -- e.g. "user:supreet-vardhamane" or "repo:owner/name"
    payload   TEXT NOT NULL,          -- raw JSON from GitHub API
    fetched_at TEXT NOT NULL
);
```

One table. Purpose is purely to avoid re-hitting GitHub's rate limit while
iterating during development, and to make repeat lookups fast. No user accounts,
no analysis-results table yet — those get added when there's a reason to persist
history (e.g. a "compare over time" feature, which is explicitly backlog).

---

## 8. Folder Structure

```
RepoLens/
├── plan.md
├── .env.example              # GITHUB_TOKEN=
├── docs/
│   ├── scoring_algorithm.md   # canonical scoring spec — source of truth for scoring.py
│   ├── ai_architecture.md     # where/how an LLM layer bolts on later (not built in MVP)
│   ├── product_requirements.md
│   ├── user_stories.md
│   ├── competitive_analysis.md
│   ├── deployment_guide.md
│   └── interview_questions.md
├── backend/
│   ├── main.py                # FastAPI app, mounts /api and static frontend
│   ├── github_client.py       # async httpx wrapper, all GitHub API calls
│   ├── scoring.py             # pure scoring functions (unit-testable, no I/O)
│   │                           # implements docs/scoring_algorithm.md — that doc is
│   │                           # the source of truth; update it first, then this file
│   ├── cache.py                # sqlite3 get/set helpers
│   └── requirements.txt        # fastapi, uvicorn, httpx, python-dotenv
└── frontend/
    ├── index.html
    ├── app.js
    └── style.css
```

No `frontend/src/`, no `package.json`, no bundler — `index.html` loads `app.js`
directly via `<script>`.

---

## 9. Build Order (MVP roadmap)

1. **`github_client.py`** — fetch user + repo list for a hardcoded username, print
   raw JSON. Verify PAT auth and rate limits work.
2. **`docs/scoring_algorithm.md`** — write the scoring spec (weights, detection
   rules, edge cases) *before* writing `scoring.py`. This is the step that's
   easy to skip and shouldn't be — it's the actual design work, and it's much
   cheaper to argue with yourself on paper than to refactor code later.
3. **`scoring.py`** — implement §2 as pure functions with unit tests using
   saved sample JSON fixtures (no live API needed to test scoring logic in
   isolation). Should be a direct translation of the doc, not a new design pass.
4. **`cache.py`** — wire in sqlite caching so repeated dev runs don't burn rate limit.
5. **`main.py`** — `/api/analyze` endpoint gluing 1–4 together, concurrent repo
   fetches with `asyncio.gather`.
6. **Frontend** — plain HTML form + fetch call + render results. No framework.
7. **Polish** — loading/error states, rate-limit-exceeded message, empty-state for
   users with 0 repos.
8. **Deploy** — single small VM or a free-tier platform (Render/Railway/Fly.io) that
   can run `uvicorn main:app`. See `docs/deployment_guide.md` for the full
   walkthrough and post-deploy checklist.

Target: steps 1, 3–6 in a single focused session each (step 2, the scoring
doc, deserves its own unhurried pass); this is a weekend-sized MVP, not a
semester project.

---

## 10. Explicitly Deferred (v2+ backlog)

Kept out of MVP on purpose — don't build these until the scoring core is working
and you've used it on real profiles. See `docs/ai_architecture.md` for how the
AI-dependent items would attach onto the existing pipeline when the time comes:

- AI-generated resume-worthiness verdicts (Feature 8)
- AI project recommendation engine (Feature 9)
- Technology gap analysis vs. job market trends (Feature 10)
- Issue/PR mining and open-source contribution score (Feature 6)
- Multi-user accounts, saved history, "compare over time"
- Recruiter mode / hiring score
- Chrome extension
- GitHub Action for auto re-analysis on push
- Docker/Postgres migration (only worth it once there's real concurrent traffic)
- Full recursive repo tree walk (MVP only checks root-level structure)

---

## 11. Environment Setup

```
# .env.example
GITHUB_TOKEN=
```

A GitHub PAT with no special scopes (public repo read is unauthenticated-eligible,
but token raises rate limit ceiling to 5000 req/hr). Never sent to the frontend —
all GitHub calls happen server-side in `github_client.py`.

---

## 12. Testing Strategy (MVP-appropriate)

- Unit tests for `scoring.py` only — pure functions, fixture JSON in/expected score
  out. This is where bugs will actually hide (edge cases like empty README, repo
  with 0 commits, missing `pushed_at`).
- Manual smoke test of `/api/analyze` against 3–4 real usernames of varying
  quality (a strong profile, a beginner profile, an empty/new account) before
  calling MVP done.
- No E2E/frontend test framework for MVP — not worth the setup cost yet.

---

## 13. Why this is still a strong portfolio project at MVP size

Even trimmed down, this touches: external API integration with auth and rate-limit
handling, async I/O, a real (if simple) scoring algorithm you designed, and a
working full-stack app with a live deploy link — which is exactly the "deployed
full-stack project" gap flagged in your GitHub profile audit. The AI/recommendation
layer can be added as a v2 write-up later without re-architecting anything here.
