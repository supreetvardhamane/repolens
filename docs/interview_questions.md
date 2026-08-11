# Interview Questions — RepoLens

Prep doc for talking about this project in interviews/resume screens. Each
question maps to a real design decision made in the docs above, so answers
are grounded in this project's actual reasoning, not generic talking points.

---

**Q: Walk me through how the scoring works. Why these weights?**
Point to `scoring_algorithm.md` §7 (`0.30*structure + 0.30*readme +
0.25*commit_quality + 0.15*activity`). Be ready to explain: structure and
README are weighted highest because they're the first things a human
actually looks at when opening a repo; activity is weighted lowest because
recency is a weaker/noisier signal of quality than what a reviewer sees on
first glance.

**Q: Why rule-based scoring instead of just asking an LLM to rate the repo?**
Reference `ai_architecture.md` §1: determinism, testability, zero
per-request cost, and explainability (`scoring_algorithm.md` §1, principle
1) — an LLM score can't be traced to a specific reason, which undermines the
"tell me exactly what to fix" value prop. Good follow-up: this doesn't mean
AI is rejected, just sequenced — see the bolt-on design in
`ai_architecture.md` §2.

**Q: How do you handle a profile with very few repos so it isn't unfairly
penalized?**
`scoring_algorithm.md` §8 — Developer Score averages the top-N (max 5)
repos by score, not all repos. Explain the reasoning: one weak/abandoned
repo shouldn't sink an otherwise strong profile, which mirrors how a human
reviewer skims a profile (they look at your best work, not your average
commit).

**Q: How would this scale if it got real traffic?**
Reference `deployment_guide.md` §7 and `plan.md` §10 — SQLite/single-process
was a deliberate MVP choice, not a limitation you didn't think about. Be
ready to say what you'd change first: move the cache to Postgres/Redis, add
a job queue for async analysis instead of synchronous request/response, and
containerize for horizontal scaling. This shows you scoped down
consciously rather than not knowing better.

**Q: What was the hardest edge case to handle?**
Good real answer: zero-commit or zero-repo accounts (`scoring_algorithm.md`
§7's renormalization rule, `user_stories.md` US-6). Explain the actual bug
class this prevents — dividing by zero / `None` poisoning the weighted
average — and why you chose to renormalize remaining weights instead of
just defaulting the missing score to 0 (defaulting to 0 would unfairly
punish new repos that simply haven't accumulated commits yet).

**Q: How do you prevent someone from gaming the score?**
`scoring_algorithm.md` §1 principle 2 and the "Explicitly Not Handled"
section (§10). Concrete example: an empty `tests/` folder or a 3-line README
stub doesn't score as well as the real thing because of length-sanity and
content checks — be ready to give the specific regex/threshold example from
§4's "Length sanity" row.

**Q: What would you build next if you had another two weeks?**
Reference `plan.md` §10 and pick 1–2 backlog items that pair naturally
with what's built — e.g. the AI qualitative-summary layer
(`ai_architecture.md`) is the most natural next step because it doesn't
require re-architecting anything, just adds an optional field to an
existing response.

**Q: Why did you cut the original 11-feature spec down to one feature?**
This is a genuinely good story for interviews — reference `plan.md` §0
directly: "Building all of that first means shipping nothing." Talk about
recognizing scope creep before it happened and making a deliberate call to
ship one feature well, with the rest explicitly documented as backlog
(not silently dropped) so the scoping decision itself is visible and
defensible.

**Q: What's the actual hard part of this project — isn't it just API calls?**
Be honest and specific: the API integration is mechanical; the actual
design work is in `scoring_algorithm.md` — deciding what "good" looks like
for a student repo, calibrating thresholds so real profiles differentiate
meaningfully (per `product_requirements.md` §4's success criteria), and
handling the edge cases that make the difference between a toy demo and
something that gives trustworthy output on arbitrary real profiles.
