# Product Requirements Document (PRD) — MVP

**Product:** RepoLens — GitHub Repository Intelligence Platform (MVP: "Developer Score")
**Status:** MVP scope, pre-build

## 1. Problem

Students accumulate GitHub repos over a CS degree but have no objective way
to know whether that profile would hold up under a recruiter's or
interviewer's quick glance. Existing stat cards (`github-readme-stats` and
similar) surface raw numbers — stars, commit counts, streaks — with no
judgment attached, so a student can't tell *good* numbers from *irrelevant*
ones.

## 2. Goal

Give a single, explainable score plus specific, fixable feedback per repo,
in under a few seconds, for any public GitHub username, with no login
required.

## 3. Target User

Primarily: CS students building a portfolio ahead of internship/placement
season, who want to audit their own profile before a recruiter does.
Secondary: the same tool used to sanity-check a specific repo before adding
it to a resume.

## 4. Success Criteria for MVP

- A user can enter any public GitHub username and get a full breakdown in
  under ~5 seconds for a profile with ~10 repos.
- Every score component is traceable to a specific, listed reason (no
  unexplained numbers).
- The tool correctly differentiates a strong profile from a weak one on
  manual smoke test (see `plan.md` §12) — i.e. scores aren't flat/undifferentiated
  across obviously different quality profiles.
- Zero required configuration beyond a GitHub PAT in `.env`.

## 5. In Scope (MVP)

See `plan.md` §3 in full. Summary:
- Profile + repo fetch via GitHub REST API
- Structure, README, commit quality, and activity sub-scores per repo
- Aggregate Developer Score (top-N repos, see `scoring_algorithm.md` §8)
- Single-page UI: username in, score + repo cards out
- SQLite response caching (not user data — just avoiding rate-limit burn)

## 6. Out of Scope (MVP) — see `plan.md` §10 for full backlog

Notably excluded: any LLM-generated content, auth/accounts, recruiter mode,
browser extension, GitHub Action, issue/PR mining, Docker/Postgres. These
are deferred, not rejected — see `ai_architecture.md` for how the AI layer
would attach later without disrupting this scope.

## 7. Non-Functional Requirements

| Requirement | Target |
|---|---|
| Response time | < 5s for a ~10-repo profile (concurrent fetches via `httpx`) |
| Rate limit handling | Graceful degraded message if GitHub 403s (rate-limited), not a raw stack trace |
| Empty-state handling | 0-repo accounts show a clear message, not a crash or a 0 score presented as "your score is 0" without context |
| Cost | $0 infra beyond a small VM/free-tier host — no paid DB, no LLM calls in v1 |
| Auth | None required for MVP; PAT is server-side only, never exposed to client |

## 8. Open Questions (to resolve during build, not before)

- Should repos with `fork: true` be excluded entirely, or included but
  visually de-emphasized? (Leaning: include but flag as fork, let the score
  speak for itself — forks with real commits on top are legitimate work.)
- Should the UI show sub-scores as radial charts or simple bars? (Deferred
  to implementation — `plan.md` §3.8 leaves this open intentionally.)

## 9. Definition of Done for MVP

All items in `plan.md` §9 (Build Order) steps 1–6 complete, plus: deployed
and reachable at a public URL, smoke-tested against 3–4 real usernames per
`plan.md` §12.
