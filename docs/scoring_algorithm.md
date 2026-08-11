# Scoring Algorithm Specification — RepoLens

**Status:** MVP v1 — rule-based, no LLM calls
**Owner:** Supreet Vardhamane
**Purpose of this doc:** This is the canonical, versioned spec for how a GitHub
profile becomes a Developer Score. Treat it as the source of truth — `scoring.py`
should be a direct implementation of what's written here, not the other way
around. If you change a weight or threshold, change it here first, bump the
version, and note *why* in the changelog at the bottom.

This document is the actual intellectual property of the project. The scraping
and UI are commodity work; the judgment encoded in these heuristics — what
"good" looks like for a student repo, and how much each signal should count —
is the differentiated part.

---

## 1. Design Principles

1. **Deterministic and explainable.** Every point awarded traces back to a
   specific, inspectable signal (a file existing, a regex matching, a date
   delta). No black box — a user should be able to see *exactly* why they got
   82 and not 90.
2. **Resistant to gaming via emptiness.** An empty `tests/` folder or a
   3-line stub README should not score the same as the real thing. Length/
   content-sanity checks exist specifically to prevent "checkbox gaming."
3. **Forgiving of small profiles.** A student with 4 repos shouldn't be
   punished for not having 20. The Developer Score aggregates over the
   **top N repos**, not all of them (see §5).
4. **Cheap to compute.** All signals come from data already fetched in
   §3.1–3.5 of `plan.md`. No additional API calls are introduced by scoring
   logic itself — scoring is a pure function over already-fetched JSON.
5. **Versioned.** Scores are only comparable within the same algorithm
   version. If weights change, old cached scores must be treated as stale
   (see §7).

---

## 2. Pipeline Overview

```
raw GitHub data (per repo)
        │
        ├─► structure_score()   ─┐
        ├─► readme_score()       ├─► repo_score()  ──┐
        ├─► commit_quality_score()┘                   │
        └─► activity_score()   ──────────────────────►│
                                                        ▼
                                        developer_score() over all repos
```

Every `*_score()` function is pure: `(repo_data: dict) -> ScoreResult`, where
`ScoreResult` includes both the numeric score and the human-readable list of
what passed/failed (needed for the "what's wrong with this repo" UI copy).

```python
# Shape used throughout scoring.py
@dataclass
class ScoreResult:
    score: int                  # 0-100
    passed: list[str]           # signals that hit
    failed: list[str]           # signals that missed (drives UI copy)
```

---

## 3. Structure Score (weight: 0.30 of repo_score)

Input: root-level contents listing from
`GET /repos/{owner}/{repo}/contents`.

| Signal | Points | Detection rule |
|---|---|---|
| Has `src/` or clear module folder | +25 | A top-level directory exists whose name is not one of `{docs, tests, test, .github, assets, examples}` AND at least one source file extension (`.py .js .ts .java .go .rs .c .cpp`) exists either in that folder or scattered — this signal specifically checks the code isn't *all* dumped in root |
| Has a tests folder | +20 | Top-level dir matching `tests/`, `test/`, or `__tests__/` (case-insensitive) |
| Has `.gitignore` | +10 | File named exactly `.gitignore` in root |
| Has a dependency manifest | +15 | Any of: `requirements.txt`, `package.json`, `pyproject.toml`, `Pipfile`, `go.mod`, `Cargo.toml`, `pom.xml`, `build.gradle` |
| Root isn't cluttered | +15 | `len(root_items) <= 8` |
| Has LICENSE | +15 | File named `LICENSE`, `LICENSE.md`, or `LICENSE.txt` |

**Cap:** `min(sum, 100)`.

**Edge cases:**
- Repo with **zero** files (empty repo, just created) → score 0, `failed` list
  includes all six signals, no crash.
- Monorepo/multi-language repos where "module folder" detection is ambiguous →
  default to awarding the point if *any* non-root-dumped source file exists;
  false positives here are acceptable, false negatives are not (be generous).
- Root clutter check counts only top-level entries, not nested — a repo with
  a clean root but a messy `src/` still passes.

---

## 4. README Score (weight: 0.30 of repo_score)

Input: raw README text from `GET /repos/{owner}/{repo}/readme` (base64-decoded).

| Signal | Points | Detection rule |
|---|---|---|
| Title + description | +15 | First non-empty line starts with `#`, AND first ~200 chars (stripped of markdown syntax) contain >20 alphabetic characters |
| Installation/Setup | +15 | Heading matches `/^#+\s*(installation|setup|getting started)/im` OR body contains a fenced code block (` ``` `) within 500 chars of a heading containing "install" or "setup" |
| Usage/How to run | +15 | Heading matches `/^#+\s*(usage|how to run|running|quick start)/im` |
| Tech stack mentioned | +15 | Heading matches `/^#+\s*(tech stack|built with|technologies)/im` OR ≥3 known tech keywords appear anywhere (React, FastAPI, Python, Node, PostgreSQL, Docker, etc. — maintained as a keyword list, not hardcoded logic) |
| Screenshots/images | +15 | Markdown image syntax `!\[.*?\]\(.*?\)` present at least once |
| Features list | +10 | Heading matches `/^#+\s*features/im` OR ≥3 consecutive markdown list items (`^[-*]\s`) appear under any heading |
| License/Contributing section | +5 | Heading matches `/^#+\s*(license|contributing)/im` |
| Length sanity | +10 | `len(readme_text.strip()) > 300` |

**Cap:** `min(sum, 100)`.

**Missing sections list** (for UI): every failed signal's human label is
returned verbatim, e.g. `["Screenshots", "Tech stack"]` — this list is what
plan.md §3.3 calls out as driving the "Missing: X, Y" UI text.

**Edge cases:**
- No README at all → `readme_score = 0`, all 8 signals in `failed`, and a
  distinct top-level flag `has_readme = false` (don't conflate "bad README"
  with "no README" in the UI copy — they need different messaging).
- README that's just a repo name and nothing else → fails length sanity,
  caps naturally low even if a couple of headings coincidentally match.

---

## 5. Commit Quality Score (weight: 0.25 of repo_score)

Input: last ≤30 commits from `GET /repos/{owner}/{repo}/commits?per_page=30`.

**Step 1 — normalize each message:**
```python
msg = commit["commit"]["message"].split("\n")[0]  # first line only
normalized = re.sub(r"[^\w\s]", "", msg).strip().lower()
```

**Step 2 — classify:**
- **Low effort** if `normalized` fully matches
  `^(fix|update|changes?|wip|asdf|test|stuff|misc|minor)$` — i.e. the *entire*
  message (after stripping punctuation) is one of these bare words. `"fix bug"`
  does NOT match; `"fix"` alone does.
- **Strong** if `len(msg) > 25` AND `msg` starts with a capitalized verb from
  a fixed allow-list: `Add, Implement, Fix, Refactor, Optimize, Remove,
  Update, Create, Improve, Migrate, Rename, Extract, Introduce`. (Note:
  "Update" alone is low-effort; "Update" as a message *prefix* followed by
  detail is fine — the low-effort check is exact-match on the whole message,
  so this is not a contradiction.)
- Everything else is **neutral** — not penalized, not rewarded.

**Step 3 — score:**
```
commit_quality_score = 100 - (low_effort_count / total_count * 100)
```
Floor at 0. If `total_count == 0` (brand-new empty repo), score is `None` and
excluded from `repo_score` weighting (§6 renormalizes weights when a
sub-score is unavailable — see §6 note).

**What gets returned for UI:** the actual list of low-effort messages found
(deduped), e.g. `["fix", "update", "wip"]`, matching plan.md's example output
in §6.

**Edge cases:**
- Squash-merged repos where every commit message is auto-generated
  (`"Merge pull request #12 from ..."`) → these are neutral, not penalized,
  since they reflect GitHub workflow, not developer effort.
- Repos with <30 total commits — just use what's available; don't pad or
  extrapolate.

---

## 6. Activity Score (weight: 0.15 of repo_score)

Input: `pushed_at` (from repo metadata) + commit dates already fetched in §5.
No extra API calls.

**Recency band** (primary signal):
| Days since `pushed_at` | Band | Points |
|---|---|---|
| < 30 | Active | 100 |
| 30–180 | Cooling | 60 |
| > 180 | Stale | 25 |

**Frequency adjustment** (secondary, ±15):
- Compute `commits_per_month` from the fetched commit window (oldest to
  newest of the ≤30 fetched commits).
- If `commits_per_month >= 4`: `+15` (capped at 100)
- If `commits_per_month < 0.5` (essentially a one-and-done dump): `-15`
- Otherwise: `+0`

```
activity_score = clamp(band_points + frequency_adjustment, 0, 100)
```

**Edge case:** single-commit repos (initial commit only) — `commits_per_month`
is undefined over a zero-length window; treat as neutral (`+0` adjustment),
band score still applies based on that one push date.

---

## 7. Repo Score (aggregate)

```
repo_score = 0.30*structure + 0.30*readme + 0.25*commit_quality + 0.15*activity
```

**Renormalization rule:** if `commit_quality_score` is `None` (zero-commit
repo, see §5), redistribute its 0.25 weight proportionally across the other
three:
```
repo_score = 0.40*structure + 0.40*readme + 0.20*activity
```
This is the one place the algorithm deviates from the flat weights in
`plan.md` §3.6 — documented here because it's a real edge case (every new
repo hits it on day one) and needs to not silently produce garbage scores.

---

## 8. Developer Score (aggregate)

1. Rank all repos by `repo_score`, descending.
2. Take `top_n = min(5, len(repos))`.
3. `base_score = mean(top_n repo_scores)`.
4. Bonuses (additive, applied to `base_score`):
   - `+5` if `account_age_days > 365`
   - `+5` if `count(repos where repo_score > 70) >= 3`
5. `developer_score = clamp(base_score + bonuses, 0, 100)`.

**Why top-N, not all repos:** documented in plan.md §3.7 — a single
abandoned fork or class assignment shouldn't drag down an otherwise strong
profile. This is a deliberate product decision, not just a math convenience:
it reflects "show your best work" rather than "average everything you've
ever pushed."

**Why bonuses are small and additive, not multiplicative:** keeps the score
dominated by actual repo quality; account age and breadth are tie-breakers,
not primary drivers. A brand-new account with 2 excellent repos should still
score respectably.

---

## 9. Versioning & Changelog

Every score returned by the API should be tagged with the algorithm version
it was computed under (`"algo_version": "1.0.0"` in the response). This
matters the moment weights change — cached/historical scores are not
comparable across versions, and the UI (or a future "compare over time"
feature, currently backlog) needs to know that.

| Version | Date | Change |
|---|---|---|
| 1.0.0 | MVP | Initial spec as described above |

**Rule going forward:** any change to a weight, threshold, or point value
bumps at minimum the patch version. Any change to *which signals exist*
(adding/removing a heuristic) bumps the minor version. Update this table
whenever `scoring.py` changes.

---

## 10. Explicitly Not Handled in v1 (by design)

- No semantic understanding of code quality — this measures *hygiene and
  presentation signals*, not whether the code is good. That's a conscious
  scope boundary, not an oversight.
- No cross-repo dedup (e.g. penalizing 5 near-identical tutorial-clone repos)
  — flagged as a good v2 heuristic once real profile data shows it's common
  enough to matter.
- No weighting by repo popularity (stars/forks) — deliberately excluded so
  the score reflects *effort and craft*, not virality, which better serves
  the "resume readiness" framing.
