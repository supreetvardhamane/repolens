# RepoLens V2 — GitHub Developer Intelligence Platform

## 0. Scope Decision (read this first)

V1 shipped one feature well: enter a GitHub username, get a Developer Score + per-repo
breakdown + actionable feedback. That foundation is solid.

V2 transforms RepoLens from a "GitHub profile analyzer" into a **Developer Intelligence
Platform** by adding the scoring dimensions that actually matter: **code quality,
engineering maturity, security, and language-specific practices** — all still deterministic,
all still explainable.

> **Philosophy unchanged:** Zero AI hand-waving. Every point traces to a specific,
> inspectable signal. A recruiter can understand *why* a score exists.

**What V2 adds:**
- 7-pillar scoring model (was 4)
- Language-specific engineering practice detection
- CI/CD and engineering maturity analysis
- Security pattern scanning
- Multi-dimensional commit analysis
- Technology stack intelligence with proficiency levels
- Portfolio classification (portfolio-worthy → low quality)
- Recruiter View UI toggle
- Custom exception hierarchy + shared HTTP client
- Comprehensive test suite + GitHub Actions CI

**Still out of scope:** AI/LLM calls, auth/login, Docker, Postgres, Redis,
background queues, issue/PR mining, trend analysis, recommendation engine.

**Supporting docs:** `docs/scoring_algorithm.md` remains the canonical spec.
Update it first, then code. If `scoring.py` and that doc disagree, the doc wins.

---

## 1. Project Overview

A single-page tool where a user types a GitHub username and gets back:

- A **Developer Score** (0–100), with 7-pillar breakdown
- Per-repository analysis: documentation, code quality, architecture, testing,
  commit quality, activity, CI/CD maturity
- Language-specific engineering practice grades (Python, JS/TS, Java, Go, Rust, C++)
- Technology stack detection with proficiency levels
- Portfolio classification (⭐ Portfolio-worthy → 🔴 Low Quality)
- Security risk detection
- Plain-language flags and actionable recommendations

## 2. Problem Statement

Students have GitHub profiles but no way to know if they're actually resume-ready.
Existing tools show raw numbers (stars, commits) with no judgment. V1 added a scoring
layer. V2 goes deeper — measuring what interviewers actually look for: code organization,
testing practices, engineering maturity, and security awareness.

## 3. V2 Feature Set

### 3.1 Profile Fetch (unchanged from V1)
Input: GitHub username.
Fetch via GitHub REST API:
- User: name, bio, followers, following, public repo count, account created date
- Repos: name, description, language, stars, forks, size, created_at, pushed_at,
  fork, archived, has_readme (via contents API), default_branch

### 3.2 Documentation Score (was "README Score", weight: 0.20)
Same regex/keyword-match approach as V1, renamed for clarity:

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

### 3.3 Code Quality Score (NEW, weight: 0.25)
Static analysis from repo root contents — no deep file reads:

| Signal | Points |
|---|---|
| Source files organized in modules (not all in root) | +20 |
| Lint configuration present (.eslintrc, ruff.toml, .flake8, pylint, etc.) | +20 |
| Format configuration present (.prettierrc, pyproject.toml [black], .editorconfig) | +15 |
| Type safety indicators (tsconfig.json, mypy.ini, py.typed) | +15 |
| Lock file present (package-lock.json, poetry.lock, Pipfile.lock, Cargo.lock) | +15 |
| .env.example present (proper secret handling) | +10 |
| No .env committed (security check) | +5 |

### 3.4 Architecture Score (enhanced "Structure Score", weight: 0.15)
Combines V1 structure checks with language-specific analysis:

Base structure signals (same as V1):
| Signal | Points |
|---|---|
| Has src/ or clear module folder | +20 |
| Has .gitignore | +10 |
| Has a dependency manifest | +15 |
| Root isn't cluttered (≤10 top-level items) | +10 |
| Has LICENSE | +15 |

Language-specific bonus (up to +30):
- Python: pyproject.toml, __init__.py, type hints config
- JS/TS: tsconfig.json, src/components/, proper package.json
- Java: Maven/Gradle structure, src/main + src/test
- Go: go.mod, cmd/, internal/, pkg/
- Rust: Cargo.toml, src/lib.rs or src/main.rs
- C++: CMakeLists.txt, include/, src/

### 3.5 Testing Score (NEW, weight: 0.15)
| Signal | Points |
|---|---|
| Has tests folder (tests/, test/, __tests__, spec/) | +30 |
| Has test configuration (pytest.ini, jest.config, vitest.config, etc.) | +25 |
| Has test runner in dependencies (pytest, jest, mocha, vitest, JUnit) | +20 |
| Has coverage configuration (.coveragerc, istanbul, nyc) | +15 |
| Test/source directory ratio exists | +10 |

### 3.6 Commit Quality Score (IMPROVED, weight: 0.10)
Multi-dimensional analysis replacing binary classification:

| Dimension | Weight |
|---|---|
| Message descriptiveness (length > 10, contains context) | 30% |
| Conventional commit prefix usage (feat:, fix:, refactor:, etc.) | 20% |
| Imperative verb usage | 15% |
| Low WIP/low-effort ratio | 20% |
| Commit size consistency (no giant dumps) | 15% |

Returns enriched commit stats for the UI.

### 3.7 Activity Score (weight: 0.05)
Same as V1:
- Days since last push → recency band (Active <30d, Cooling 30–180d, Stale >180d)
- Commit frequency adjustment (±15)

### 3.8 CI/CD Score (NEW, weight: 0.10)
| Signal | Points |
|---|---|
| .github/workflows/ directory | +25 |
| Dockerfile or docker-compose.yml | +20 |
| Lint config (eslint, ruff, flake8) | +15 |
| Format config (prettier, black) | +10 |
| Test config (pytest.ini, jest.config) | +15 |
| .editorconfig | +5 |
| Pre-commit hooks (.pre-commit-config.yaml) | +10 |

### 3.9 Repo Score (aggregate)
```
repo_score = 0.20*documentation + 0.25*code_quality + 0.15*architecture
           + 0.15*testing + 0.10*commit_quality + 0.05*activity + 0.10*cicd
```

Renormalization: if any sub-score is `None`, redistribute its weight proportionally.

### 3.10 Developer Score (aggregate)
1. Classify repos: portfolio-worthy / strong / needs-improvement / low-quality / fork / archived
2. Score = weighted mean of top N non-fork repos (N=5 or fewer)
3. Bonuses: +5 account age > 1yr, +5 if ≥3 repos > 70, +3 if ≥1 portfolio-worthy repo
4. Capped at 100

### 3.11 Security Analysis
Pattern-based detection from repo root contents:
- `.env` file committed (not `.env.example`)
- Secret file patterns (*.pem, *.key, id_rsa)
- Known credential filenames
Returns: risk level (none/low/medium/high) + findings list

### 3.12 Technology Detection
- Detect from: file extensions, manifests, README keywords, repo language field
- Categorize: Backend / Frontend / Database / DevOps / Testing / ML
- Proficiency: based on repo count + tooling depth

### 3.13 Portfolio Classification
| Category | Criteria |
|----------|----------|
| ⭐ Portfolio-worthy | Score ≥ 80, has README, has tests, not fork |
| 🟢 Strong | Score ≥ 65, has README |
| 🟡 Needs Improvement | Score 40–64 |
| 🔴 Low Quality | Score < 40 |
| 📦 Fork | `fork: true` |
| 🗃️ Archived | `archived: true` |

### 3.14 Output UI
Single page with two modes:
- **Developer View**: Full analytics dashboard with all 7 pillars, tech stack,
  security findings, commit stats, engineering maturity checklist
- **Recruiter View**: Simplified card showing Developer Score, top projects,
  strongest skills, concerns

---

## 4. Tech Stack

| Layer | Choice | Why |
|---|---|---|
| Backend | **Python + FastAPI** | async, minimal boilerplate, good for I/O-bound GitHub API calls |
| HTTP client | `httpx` (async, **shared client** via lifespan) | connection pooling, fewer TCP connections |
| Storage | **SQLite via stdlib `sqlite3`** | zero setup, file-based cache |
| Frontend | **Vanilla HTML/CSS/JS** | no npm/build/bundler |
| Auth to GitHub | Personal Access Token in `.env`, server-side only | 5000 req/hr rate limit |
| Testing | **pytest + pytest-asyncio** | modern fixtures, async test support |
| Linting | **ruff** | fast Python linter |
| CI | **GitHub Actions** | automated lint + test on PR |

---

## 5. Architecture

```
Browser (index.html + app.js)
        |
        |  fetch('/api/analyze?username=...')
        v
FastAPI app (main.py)
        |
        |-- exceptions.py      --> custom exception hierarchy
        |-- github_client.py   --> shared httpx.AsyncClient, rate limit parsing
        |-- scoring.py         --> 7-pillar scoring engine (pure functions)
        |-- language_analysis.py --> language-specific practice detection
        |-- code_quality.py    --> static code quality signals
        |-- cicd_analysis.py   --> CI/CD & engineering maturity
        |-- security_analysis.py --> security pattern detection
        |-- tech_detection.py  --> technology stack intelligence
        |-- cache.py           --> sqlite3, cache raw GitHub responses ~1hr
        v
   sqlite3 file (cache.db)
```

---

## 6. API Design

### `GET /api/analyze?username={username}`
Returns enriched V2 response (see docs/scoring_algorithm.md for full schema).

### `GET /api/health`
Returns `{"status": "ok", "app": "RepoLens", "algo_version": "2.0.0"}`.

---

## 7. Folder Structure (V2)

```
RepoLens/
├── plan.md
├── memory.md
├── .env.example
├── .github/
│   └── workflows/
│       └── ci.yml
├── docs/
│   ├── scoring_algorithm.md
│   ├── ai_architecture.md
│   ├── product_requirements.md
│   ├── user_stories.md
│   ├── competitive_analysis.md
│   ├── deployment_guide.md
│   └── interview_questions.md
├── backend/
│   ├── main.py
│   ├── exceptions.py
│   ├── github_client.py
│   ├── scoring.py
│   ├── language_analysis.py
│   ├── code_quality.py
│   ├── cicd_analysis.py
│   ├── security_analysis.py
│   ├── tech_detection.py
│   ├── cache.py
│   ├── requirements.txt
│   └── tests/
│       ├── __init__.py
│       ├── conftest.py
│       ├── test_scoring.py
│       ├── test_code_quality.py
│       ├── test_language_analysis.py
│       ├── test_cicd_analysis.py
│       ├── test_security_analysis.py
│       ├── test_tech_detection.py
│       ├── test_commit_analysis.py
│       ├── test_github_client.py
│       ├── test_api.py
│       └── fixtures/
│           ├── python_repo.json
│           ├── js_repo.json
│           ├── empty_repo.json
│           └── perfect_repo.json
└── frontend/
    ├── index.html
    ├── app.js
    └── style.css
```

---

## 8. Build Order (V2)

1. **Backend Foundation** (no dependencies between these):
   - `exceptions.py` — custom exception hierarchy
   - `language_analysis.py` — language-specific engineering practices
   - `code_quality.py` — static code quality signals
   - `cicd_analysis.py` — CI/CD and engineering maturity
   - `security_analysis.py` — security pattern detection
   - `tech_detection.py` — technology stack intelligence

2. **Core Updates** (depend on step 1):
   - `scoring.py` — new 7-pillar model, improved commits, portfolio classification
   - `github_client.py` — shared client, rate limit parsing, custom exceptions
   - `cache.py` — single init, cleaner API
   - `requirements.txt` — add pytest, pytest-asyncio, ruff

3. **API Layer** (depends on step 2):
   - `main.py` — lifespan, exception handlers, enriched response, new analysis pipeline

4. **Frontend** (depends on step 3):
   - `index.html` — V2 dashboard, recruiter view toggle
   - `app.js` — 7-pillar rendering, tech radar, commit stats, security alerts
   - `style.css` — V2 design system

5. **Testing & CI** (depends on all above):
   - `tests/` — comprehensive test suite
   - `.github/workflows/ci.yml` — automated CI

6. **Documentation** (final):
   - `docs/scoring_algorithm.md` — V2 spec
   - `README.md` — updated features, architecture, screenshots

---

## 9. Explicitly Deferred (v3+ backlog)

- AI-generated resume-worthiness verdicts
- AI project recommendation engine ("build this next")
- Technology gap analysis vs. job market
- Issue/PR mining and collaboration score
- Resume Readiness Score (first-class feature)
- Recruiter hiring score with interview recommendations
- Trend analysis / score history over time
- Git history intelligence (dev patterns, consistency)
- Redis / Postgres migration
- Chrome extension
- GitHub Action for auto re-analysis
- Docker containerization

---

## 10. Environment Setup

```
# .env.example
GITHUB_TOKEN=
```

---

## 11. Testing Strategy (V2)

- **Unit tests** for all analysis modules (scoring, code_quality, language_analysis,
  cicd_analysis, security_analysis, tech_detection) using fixture JSON
- **API tests** using FastAPI TestClient with mocked GitHub responses
- **Edge case coverage**: empty repos, zero commits, forks, archived repos,
  rate limits, API timeouts, 100+ repos, malformed data
- **CI**: GitHub Actions runs ruff + pytest on every push/PR

---

## 12. Why V2 is a strong portfolio upgrade

V2 demonstrates: custom static analysis engine design, language-aware heuristics,
security scanning, multi-dimensional scoring with explainable weights, production-grade
error handling, connection pooling, comprehensive testing, and CI/CD — the exact
engineering practices the tool itself measures. That's a meta-differentiator
interviewers will notice.
