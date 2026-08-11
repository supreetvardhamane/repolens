# AI Architecture (Future — Not Required for MVP)

**Status:** Design reference only. MVP v1 ships with zero LLM calls — see
`plan.md` §0. This doc exists so that when the qualitative layer *is* added,
it's bolted onto the existing pipeline cleanly instead of forcing a rewrite.

---

## 1. Why AI is deferred, not absent

The scoring core (`scoring.py`) is intentionally rule-based so that:
- It's free to run at any volume (no API cost per analysis)
- It's deterministic and testable with fixtures (see `scoring_algorithm.md` §1)
- It ships without an LLM API key dependency

The AI layer's job, when added, is **not** to replace the score — it's to
turn the score's structured output into a paragraph of qualitative advice a
human would find more natural to read than a bullet list of flags.

## 2. Where AI plugs into the existing pipeline

```
[existing] GET /api/analyze
                │
                ▼
      scoring.py output (JSON: scores + passed/failed signal lists)
                │
                ▼
   ┌─────────────────────────────────┐
   │  NEW: ai_summary.py (optional)  │
   │  - takes ScoreResult objects    │
   │  - single LLM call per repo,    │
   │    or one batched call for the  │
   │    whole profile                │
   └─────────────────────────────────┘
                │
                ▼
   response gains optional "ai_summary" field per repo, e.g.:
   "This repo has a solid structure but the README doesn't explain how to
   run it locally — that's usually the first thing a recruiter checks."
```

The AI layer consumes the *already-computed* `passed`/`failed` signal lists
from each `ScoreResult` (see `scoring_algorithm.md` §2) — it never
re-derives judgments from raw repo data itself. This keeps scores
deterministic and the AI's job strictly explanatory/advisory.

## 3. Prompting approach (sketch, not final)

- Input to the model: the repo's structured score breakdown + missing
  sections list + low-effort commit examples (all already computed, zero
  extra GitHub calls).
- Output: 2–3 sentences of plain-language, specific, actionable feedback —
  explicitly instructed to reference the *actual* missing items rather than
  generic advice ("no tests folder" not "consider testing more").
- One call per repo is simplest; batching all repos into one call with a
  JSON response (see the "structured outputs in XML/JSON" pattern) is
  cheaper and likely sufficient quality for this use case.

## 4. Where this would live in the codebase

```
backend/
├── main.py
├── github_client.py
├── scoring.py          # unchanged — AI layer never modifies this
├── cache.py
└── ai_summary.py        # NEW — pure function: ScoreResult -> str, optional
```

`ai_summary.py` should be feature-flagged (e.g. `ENABLE_AI_SUMMARY` env var)
so the app runs identically with or without an LLM key configured — the
rule-based score and flags are always the source of truth; AI is additive.

## 5. Explicitly out of scope for this doc

Full designs for the deferred features in `plan.md` §10 (resume-worthiness
verdicts, project recommendations, tech-gap analysis, recruiter mode) are
**not** covered here — those are separate, larger features that would each
warrant their own design doc once the core product has real usage data to
design against. This doc only covers the smallest, most immediately useful
AI addition: turning existing scores into readable prose.
