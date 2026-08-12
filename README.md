# RepoLens — GitHub Developer Intelligence Platform

[![RepoLens CI](https://github.com/supreetvardhamane/repolens/actions/workflows/ci.yml/badge.svg)](https://github.com/supreetvardhamane/repolens/actions/workflows/ci.yml)
![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)
![Algorithm Version](https://img.shields.io/badge/algorithm-v2.0.0--7pillar-emerald.svg)
![License](https://img.shields.io/badge/license-MIT-purple.svg)

> **Understand what your GitHub says about you.**
> Transparent, rule-based 7-pillar developer portfolio auditor that evaluates documentation, code quality, architecture, testing, commit hygiene, activity recency, and CI/CD engineering maturity.

---

## 🌟 Why RepoLens?

CS students and developers build repositories, but have no transparent way to know if their profile is **resume-ready**. Standard stat cards display vanity metrics (commits, stars) without judgment.

RepoLens provides **zero AI hand-waving** developer intelligence:
- **Explainable & Deterministic:** Every point traces directly to an inspectable signal.
- **7-Pillar Scoring Model:** Documentation, Code Quality, Architecture, Testing, Commits, Activity, and CI/CD Maturity.
- **Language-Specific Practice Detection:** Tailored auditing for Python, JavaScript/TypeScript, Java, Go, Rust, and C/C++.
- **Security Pattern Scanning:** Detects committed `.env` files, SSH keys, certificates, and credential leaks.
- **Technology Stack Intelligence:** Automatic tech stack discovery with category grouping.
- **Portfolio Classification:** Categorizes repos from ⭐ Portfolio-Worthy to 🔴 Low Quality.
- **Recruiter View Toggle:** Instantly switch between Developer Deep-Dive and Candidate Highlight view.

---

## 🏗️ Architecture & Stack

```
 ┌─────────────────────────────────────────────────────────┐
 │                   Browser Client                        │
 │     Vanilla HTML5 / CSS3 (Dark-First) / JS App          │
 └────────────────────────────┬────────────────────────────┘
                              │ fetch('/api/analyze?username=...')
                              ▼
 ┌─────────────────────────────────────────────────────────┐
 │                    FastAPI Backend                      │
 │    Lifespan Connection Pool & Custom Exception Handlers │
 └──────┬─────────────────────┬─────────────────────┬──────┘
        │                     │                     │
        ▼                     ▼                     ▼
 ┌─────────────┐       ┌─────────────┐       ┌─────────────┐
 │ GitHub API  │       │ SQLite3 DB  │       │ Scoring &   │
 │   Client    │       │ Response    │       │ Static      │
 │ (httpx)     │       │ Cache       │       │ Engine (v2) │
 └─────────────┘       └─────────────┘       └─────────────┘
```

- **Backend:** Python, FastAPI, Asyncio, `httpx` (shared client connection pool), SQLite3
- **Scoring Engine:** Pure deterministic functions (no external LLM/AI dependency)
- **Frontend:** Zero-build Vanilla HTML/CSS/JS with CSS variable tokens (Dark/Light themes)
- **CI/CD & Testing:** `pytest`, `ruff`, GitHub Actions CI workflow

---

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.10+
- Optional: GitHub Personal Access Token (PAT) to raise rate limit from 60/hr to 5,000/hr

### 2. Environment Setup
```bash
# Clone the repository
git clone https://github.com/supreetvardhamane/repolens.git
cd repolens

# Create and activate virtual environment
python -m venv backend/venv
source backend/venv/bin/activate  # On Windows: backend\venv\Scripts\activate

# Install dependencies
pip install -r backend/requirements.txt

# (Optional) Set up GitHub Token
cp .env.example backend/.env
# Edit backend/.env and set GITHUB_TOKEN=your_pat_here
```

### 3. Run Application Server
```bash
# Start FastAPI application
python backend/main.py
# or: uvicorn backend.main:app --reload --port 8000
```
Open `http://localhost:8000` in your browser.

---

## 🧪 Running Tests

RepoLens includes unit tests covering 100% of the scoring engine, code quality signals, security checks, language analysis, and custom exceptions.

```bash
# Run all unit tests
python -m unittest backend/test_scoring.py

# Or run with pytest
pytest backend/test_scoring.py
```

---

## 📄 License

MIT License — see LICENSE file.
