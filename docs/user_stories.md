# User Stories — MVP

Format: `As a [user], I want [capability], so that [benefit].`
Each story includes acceptance criteria tied to concrete pipeline behavior
from `plan.md` / `scoring_algorithm.md`.

---

### US-1: Analyze a profile by username
**As a** student, **I want** to type my GitHub username and get a score,
**so that** I know where my profile stands without manually auditing every repo.

**Acceptance criteria:**
- Submitting a valid public username returns a Developer Score + per-repo
  breakdown within ~5 seconds for a typical profile.
- Submitting a username that doesn't exist returns a clear "user not found"
  message, not a raw 404 or stack trace.

---

### US-2: Understand *why* a repo scored the way it did
**As a** student, **I want** to see which specific signals passed or failed
in a repo, **so that** I know exactly what to fix, not just that something's wrong.

**Acceptance criteria:**
- Each repo card is expandable and shows the missing README sections list
  (per `scoring_algorithm.md` §4) and flagged low-effort commit messages
  (per §5) verbatim.
- No sub-score is shown without at least one traceable reason if it's below
  a "good" threshold.

---

### US-3: Not be punished for a small portfolio
**As a** first/second-year student with only 3–4 repos, **I want** my score
to reflect my best work, **so that** having fewer repos than a senior
student doesn't automatically tank my score.

**Acceptance criteria:**
- Developer Score aggregates over top-N (max 5) repos, not all repos
  (`scoring_algorithm.md` §8) — verified by a fixture test where an
  abandoned/low-effort repo is added to an otherwise-strong profile and the
  aggregate score doesn't drop meaningfully.

---

### US-4: See activity/recency at a glance
**As a** recruiter (secondary persona) or the student themself, **I want**
to see whether a repo is actively maintained, **so that** I can judge if
it's a live project or an abandoned assignment.

**Acceptance criteria:**
- Each repo shows a recency band (Active / Cooling / Stale) per
  `scoring_algorithm.md` §6, derived from `pushed_at`.

---

### US-5: Trust that scores aren't gamed by empty scaffolding
**As a** user, **I want** an empty `tests/` folder or a stub README to *not*
score as well as the real thing, **so that** the score reflects genuine
effort, not checkbox-ticking.

**Acceptance criteria:**
- README length-sanity check (§4, "Length sanity" signal) rejects sub-300-char
  stubs even if headings are present.
- Structure score's module-folder signal requires actual source files, not
  just an empty directory.

---

### US-6: Handle a brand-new / empty account gracefully
**As a** user with a fresh GitHub account (0 or 1 repos), **I want** a
sensible result instead of an error, **so that** the tool is usable at any
stage of my portfolio-building journey.

**Acceptance criteria:**
- 0-repo account: clear empty-state message, no crash, no misleading "0/100"
  presented without context (per `product_requirements.md` §7).
- 1 repo with 0 commits: commit-quality weight renormalizes per
  `scoring_algorithm.md` §7 rather than producing a `None`-poisoned score.

---

### US-7: Not get rate-limited on repeat testing
**As a** developer building/testing this tool, **I want** repeated lookups
of the same username to be cached, **so that** I don't burn my GitHub API
rate limit during development.

**Acceptance criteria:**
- Second request for the same username within the cache TTL (~1hr, per
  `plan.md` §5/§7) serves from `cache.db` instead of hitting GitHub again.

---

### US-8 (backlog, not MVP): Get AI-written qualitative feedback
**As a** student, **I want** a natural-language paragraph summarizing my
repo's strengths/weaknesses, **so that** I get more actionable, human-readable
advice than a raw signal list.

**Acceptance criteria (future):** see `ai_architecture.md` — explicitly
deferred, not part of MVP Definition of Done.
