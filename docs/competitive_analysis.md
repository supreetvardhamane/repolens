# Competitive Analysis

**Purpose:** Understand what exists already so the MVP is positioned as a
genuine gap-filler, not a reskin of an existing tool.

## 1. Existing Tools in the Space

| Tool | What it does | What it lacks (the gap this project fills) |
|---|---|---|
| `github-readme-stats` | Renders an embeddable SVG card with stars, commits, streak, top languages | Purely descriptive — no judgment, no "is this good," no per-repo feedback |
| `wakatime` / coding-time trackers | Tracks time-in-editor, language breakdown | Measures activity, not output quality or resume-readiness; requires ongoing opt-in tracking |
| GitHub's own profile/contribution graph | Shows commit heatmap | Rewards *any* commit activity equally — doesn't distinguish `"fix"` spam commits from real work, doesn't look at README/structure at all |
| Resume-scoring tools (generic, not GitHub-specific) | Parse a resume PDF, score against ATS heuristics | Don't look at actual code/repos at all — operate one level removed from the evidence |
| Manual portfolio review (career counselors, seniors) | Qualitative, personalized feedback | Doesn't scale, not available on-demand, inconsistent between reviewers |

## 2. Where RepoLens Sits

The gap: **nothing combines objective repo-level signals (structure, README
completeness, commit hygiene, activity) into a single explainable score with
concrete "fix this" feedback, on demand, for free.** Stat cards show raw
numbers; RepoLens adds the scoring/judgment layer on top of the same
underlying data source (GitHub's public API).

## 3. Differentiation Strategy for MVP

1. **Explainability over raw numbers** — every score ships with a `passed`/
   `failed` signal list (see `scoring_algorithm.md` §2), not just a black-box
   number. This is the single biggest differentiator vs. stat-card tools.
2. **Fixable feedback, not just diagnosis** — missing README sections and
   flagged commits are things a user can act on in an afternoon, unlike a
   generic "your profile is weak" verdict.
3. **No account required** — read-only public API usage means zero signup
   friction, unlike tools that require OAuth/account linking to show even
   basic stats.
4. **Honest scope** — this is explicitly *not* trying to be a full AI career
   coach at MVP stage (see `plan.md` §0/§10). That restraint is itself a
   differentiator: a tool that does one thing well beats a bloated tool that
   promises 11 features and ships none well.

## 4. Risks / Where Competitors Could Catch Up

- `github-readme-stats` or similar could add a "score" feature — mitigated
  by the fact that the actual differentiated value (the scoring
  *heuristics* in `scoring_algorithm.md`) is non-trivial design work, not
  just a UI addition.
- An LLM-wrapper competitor could ship "paste your GitHub, get AI feedback"
  faster by skipping the rule-based layer entirely — but that approach is
  non-deterministic, expensive per-request, and harder to trust/explain,
  which RepoLens treats as a feature, not a limitation (see
  `ai_architecture.md` §1 on why AI is additive, not foundational).

## 5. Positioning Statement (for README / pitch use)

> Unlike GitHub stat cards that just display numbers, RepoLens tells you
> *whether those numbers are good* and exactly what to fix — no AI
> hand-waving, just transparent, rule-based scoring you can inspect and
> trust.
