# RepoLens — GitHub Developer Intelligence Platform

> **Understand what your GitHub profile says about you.**  
> A transparent, rule-based developer profile auditor and scoring engine.

---

## 🎯 Overview

**RepoLens** is a lightweight, full-stack web application that audits public GitHub profiles to determine resume-readiness and portfolio quality. Unlike static badge tools that display raw numbers (stars, commit counts) with no judgment, RepoLens evaluates code structure, documentation completeness, commit message hygiene, and maintenance recency to generate actionable, fixable feedback.

- **Developer Score (0–100):** Aggregated score across your top repositories plus profile health tie-breakers.
- **Per-Repository Sub-Scores:** Detailed breakdown of Structure, README, Commit Quality, and Activity.
- **Priority Improvements Engine:** Surfaces actionable, high-impact recommendations to improve your portfolio before recruiters see it.
- **Zero AI Hand-Waving:** 100% deterministic, rule-based heuristics. Fully traceable and reproducible.

---

## 🛠️ Tech Stack

| Layer | Choice | Rationale |
|---|---|---|
| **Backend** | Python + FastAPI | Asynchronous I/O, minimal boilerplate, high-throughput GitHub API calls |
| **HTTP Client** | `httpx` (async) | Concurrent repository fetching with zero thread-locking |
| **Caching** | SQLite (`sqlite3`) | File-based local cache (1-hr TTL) to avoid hitting GitHub API rate limits |
| **Frontend** | Vanilla HTML5 / CSS3 / JavaScript | Modern dark-first UI inspired by Linear, Vercel & Raycast. Zero build steps, zero npm dependencies |

---

## ⚙️ How Scoring Works

RepoLens scores repositories based on 4 key pillars documented in [`docs/scoring_algorithm.md`](docs/scoring_algorithm.md):

```
                       ┌─────────────────────────┐
                       │   GitHub REST API Data  │
                       └────────────┬────────────┘
                                    │
         ┌──────────────────┬───────┴──────────┬──────────────────┐
         ▼                  ▼                  ▼                  ▼
┌─────────────────┐┌─────────────────┐┌─────────────────┐┌─────────────────┐
│ Structure (30%) ││  README (30%)   ││  Commits (25%)  ││ Activity (15%)  │
│ - src/ directory││ - Title & Desc  ││ - Verb prefixes ││ - Push recency  │
│ - tests/ folder ││ - Installation  ││ - Low-effort    ││ - Frequency / mo│
│ - .gitignore    ││ - Usage guide   ││   penalty       ││                 │
│ - Manifest file ││ - Tech stack    ││                 ││                 │
│ - LICENSE       ││ - Screenshots   ││                 ││                 │
└────────┬────────┘└────────┬────────┘└────────┬────────┘└────────┬────────┘
         │                  │                  │                  │
         └──────────────────┴────────┬─────────┴──────────────────┘
                                     ▼
                          ┌─────────────────────┐
                          │ Aggregate Repo Score│
                          └──────────┬──────────┘
                                     ▼
                          ┌─────────────────────┐
                          │   Developer Score   │
                          │   (Top-N Averaged)  │
                          └─────────────────────┘
```

1. **Structure Score (30%):** Checks for module organization (`src/`), test directories (`tests/`), `.gitignore`, dependency manifests (`package.json`, `requirements.txt`), LICENSE, and root clutter.
2. **README Score (30%):** Evaluates section presence (Installation, Usage, Tech Stack, Features, Screenshots) and length sanity without needing LLMs.
3. **Commit Quality Score (25%):** Penalizes low-effort single-word commit messages (`fix`, `update`, `wip`) and rewards action-oriented verbs (`Add`, `Refactor`, `Implement`).
4. **Activity Score (15%):** Classifies pushes into recency bands (*Active* <30d, *Cooling* 30–180d, *Stale* >180d) and commit frequency.
5. **Developer Score:** Averages your **top 5 repositories** (preventing an abandoned fork from dragging down your score) with small bonuses for account age (>1 yr) and breadth of high-scoring projects.

---

## 🚀 Quick Start

### 1. Prerequisites
- **Python 3.11+**
- Optional but recommended: A GitHub Personal Access Token (PAT) to raise your API rate limit from 60 to 5,000 requests/hour.

### 2. Installation

```bash
# Clone the repository
git clone https://github.com/your-username/RepoLens.git
cd RepoLens

# Set up Python virtual environment
cd backend
python3 -m venv venv
source venv/bin/activate    # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Configuration
Create a `.env` file inside `backend/` or the root directory:

```bash
cp ../.env.example .env
```

Edit `.env` and insert your GitHub token:
```env
GITHUB_TOKEN=ghp_your_actual_token_here
```

### 4. Run the Application

```bash
# From the backend directory with venv activated:
uvicorn main:app --reload --port 8000
```
Open your browser and visit: **`http://localhost:8000`**

---

## 🧪 Running Tests

RepoLens includes a comprehensive unit test suite covering 100% of the scoring algorithm heuristics and edge cases:

```bash
# From the project root directory:
PYTHONPATH=backend python3 -m unittest backend/test_scoring.py
```

---

## 📂 Project Structure

```
RepoLens/
├── plan.md                   # Project design spec & scope decision
├── memory.md                 # Development roadmap & execution log
├── .env.example              # Environment variable template
├── .gitignore
├── README.md
├── docs/                     # Specifications & design documentation
│   ├── scoring_algorithm.md  # Canonical spec for every heuristic & weight
│   ├── product_requirements.md
│   ├── ai_architecture.md
│   ├── competitive_analysis.md
│   ├── deployment_guide.md
│   ├── interview_questions.md
│   └── user_stories.md
├── backend/                  # FastAPI Application
│   ├── main.py               # API routes & static file server
│   ├── scoring.py            # Pure scoring engine
│   ├── github_client.py      # Async GitHub REST client
│   ├── cache.py              # SQLite response caching
│   ├── test_scoring.py       # Unit tests for scoring engine
│   └── requirements.txt
└── frontend/                 # Static Frontend (Zero Build Step)
    ├── index.html            # Semantic HTML layout
    ├── style.css             # Dark-first CSS design system & custom properties
    └── app.js                # Vanilla JS state, animations & API consumer
```

---

## 📄 License

Distributed under the MIT License. See `LICENSE` for details.
