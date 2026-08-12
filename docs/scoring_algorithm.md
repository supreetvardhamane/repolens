# Scoring Algorithm Specification — RepoLens V2

**Status:** V2 — Rule-based 7-Pillar Heuristic Model
**Owner:** Supreet Vardhamane
**Version:** 2.0.0

This document is the canonical, versioned specification for how a GitHub profile is transformed into a **Developer Score**.

---

## 1. Design Principles

1. **Zero AI Hand-Waving.** Every single point awarded or deducted traces back to an inspectable, rule-based signal (file existence, regex match, date delta, static structure).
2. **7 Pillars of Developer Intelligence.** Evaluates:
   - **Documentation (20%)**
   - **Code Quality (25%)**
   - **Architecture & Language Practices (15%)**
   - **Testing (15%)**
   - **Commit Quality (10%)**
   - **Activity & Recency (5%)**
   - **CI/CD & Engineering Maturity (10%)**
3. **Portfolio-Worthy Classification.** Categorizes repos into ⭐ Portfolio-Worthy, 🟢 Strong, 🟡 Needs Improvement, 🔴 Low Quality, 📦 Fork, and 🗃️ Archived.
4. **Security Awareness.** Scans for committed `.env` files, private keys (`*.pem`, `id_rsa`), and credentials to flag security risks.
5. **Technology Stack Intelligence.** Detects frameworks, tools, and languages with category grouping and confidence tracking.

---

## 2. Pipeline Overview

```
raw GitHub data (contents, readme, commits, metadata)
                        │
  ┌─────────────────────┼─────────────────────┬─────────────────────┐
  ▼                     ▼                     ▼                     ▼
Documentation         Code Quality          Architecture          Testing
(20%)                 (25%)                 (15%)                 (15%)
  │                     │                     │                     │
  ├─────────────────────┼─────────────────────┼─────────────────────┘
  ▼                     ▼                     ▼
Commits               Activity              CI/CD
(10%)                 (5%)                  (10%)
  │                     │                     │
  └─────────────────────┴─────────────────────┘
                        │
                        ▼
               Repo Score (0 - 100)
                        │
                        ▼
      Portfolio Classification & Developer Score
```

---

## 3. Pillar Breakdown

### 3.1 Documentation Score (20%)
- Title + description (+15)
- Installation/Setup instructions (+15)
- Usage / How to run (+15)
- Tech stack mentioned (+15)
- Screenshots/images (+15)
- Features list (+10)
- License/Contributing (+5)
- Length sanity (>300 chars) (+10)

### 3.2 Code Quality Score (25%)
- Source organized in modules (+20)
- Lint configuration present (.eslintrc, ruff.toml, flake8, etc.) (+20)
- Format configuration present (.prettierrc, editorconfig, etc.) (+15)
- Type safety indicators (tsconfig.json, mypy.ini, py.typed) (+15)
- Lock file present (package-lock.json, poetry.lock, Cargo.lock) (+15)
- Environment template (.env.example) (+10)
- No committed secrets (.env file) (+5)

### 3.3 Architecture & Language Practices Score (15%)
- Has src/ or module directory (+20)
- Has .gitignore (+15)
- Has dependency manifest (+15)
- Uncluttered root directory (<=10 items) (+10)
- Has LICENSE (+10)
- Language-specific engineering practices bonus (Python, JS/TS, Java, Go, Rust, C++) (+30 max)

### 3.4 Testing Score (15%)
- Has tests directory (tests/, test/, __tests__, spec/) (+40)
- Has test framework config (pytest.ini, jest.config, vitest.config, conftest.py) (+35)
- Follows test naming conventions (+25)

### 3.5 Commit Quality Score (10%)
- Multi-dimensional analysis:
  - Descriptive message length (>15 chars, contains context)
  - Conventional commit usage (feat:, fix:, docs:, refactor:, etc.) (+10 bonus if >=50%)
  - Low-effort WIP penalty (-0.8 points per % of WIP/low effort commits)
  - Descriptiveness bonus (+10 if >=70%)

### 3.6 Activity Score (5%)
- Recency Band based on `pushed_at`:
  - **Active** (< 30 days): 100 pts
  - **Cooling** (30–180 days): 60 pts
  - **Stale** (> 180 days): 25 pts

### 3.7 CI/CD & Engineering Maturity Score (10%)
- CI/CD pipeline (.github/workflows, .gitlab-ci.yml, Jenkinsfile) (+25)
- Containerization (Dockerfile, docker-compose.yml) (+20)
- Lint configuration (+15)
- Format configuration (+10)
- Test configuration (+15)
- Editor config (+5)
- Pre-commit hooks (.pre-commit-config.yaml) (+10)

---

## 4. Portfolio Classification

| Classification | Criteria |
|----------------|----------|
| ⭐ **Portfolio-Worthy** | Score >= 80, has README, has tests, not fork, not archived |
| 🟢 **Strong** | Score >= 65, has README, not fork |
| 🟡 **Needs Improvement** | Score 40 - 64 |
| 🔴 **Low Quality** | Score < 40 |
| 📦 **Fork** | `is_fork == True` |
| 🗃️ **Archived** | `is_archived == True` |

---

## 5. Developer Score Formula

1. Exclude forks and archived repos from base calculation.
2. Sort remaining repos by `repo_score` descending.
3. Take top_n = min(5, len(repos)).
4. `base_score = average(top_n repo_scores)`.
5. Add bonuses:
   - **+5** if account age > 365 days
   - **+5** if >= 3 repos score > 70
   - **+3** if >= 1 portfolio-worthy repo
6. `developer_score = clamp(base_score + bonuses, 0, 100)`.

---

## 6. Versioning

- Version: **2.0.0**
- Previous: 1.0.0 (4-pillar model)
