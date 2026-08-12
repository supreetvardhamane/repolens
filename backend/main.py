import asyncio
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone

# Ensure backend directory is in Python path regardless of execution CWD
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from exceptions import (
    RepoLensError,
    GitHubUserNotFound,
    GitHubRateLimitExceeded,
    GitHubAuthenticationError,
    GitHubAPIError,
    RepositoryAnalysisError
)

from github_client import (
    fetch_user_profile,
    fetch_user_repos,
    fetch_repo_contents,
    fetch_repo_readme,
    fetch_repo_commits,
    close_client,
    rate_limit_info
)

from scoring import (
    calculate_documentation_score,
    calculate_architecture_score,
    calculate_testing_score,
    calculate_commit_quality_score,
    calculate_activity_score,
    calculate_repo_score_v2,
    calculate_developer_score_v2,
    classify_portfolio_repo
)

from code_quality import calculate_code_quality_score
from cicd_analysis import calculate_cicd_score
from security_analysis import analyze_security
from tech_detection import detect_tech_stack, TechStackResult
from language_analysis import analyze_language_practices

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await close_client()

app = FastAPI(
    title="RepoLens API",
    version="2.0.0",
    description="Developer Intelligence Platform — 7-pillar rule-based GitHub profile auditor",
    lifespan=lifespan
)

# Custom exception handlers
@app.exception_handler(GitHubUserNotFound)
async def user_not_found_handler(request: Request, exc: GitHubUserNotFound):
    return JSONResponse(status_code=404, content={"detail": str(exc), "code": "USER_NOT_FOUND"})

@app.exception_handler(GitHubRateLimitExceeded)
async def rate_limit_handler(request: Request, exc: GitHubRateLimitExceeded):
    return JSONResponse(
        status_code=403,
        content={
            "detail": str(exc),
            "code": "RATE_LIMIT_EXCEEDED",
            "rate_limit": {
                "remaining": exc.remaining,
                "limit": exc.limit,
                "reset_at": exc.reset_at
            }
        }
    )

@app.exception_handler(GitHubAuthenticationError)
async def auth_error_handler(request: Request, exc: GitHubAuthenticationError):
    return JSONResponse(status_code=401, content={"detail": str(exc), "code": "AUTH_ERROR"})

@app.exception_handler(GitHubAPIError)
async def api_error_handler(request: Request, exc: GitHubAPIError):
    return JSONResponse(status_code=exc.status_code, content={"detail": str(exc), "code": "GITHUB_API_ERROR"})

@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "app": "RepoLens",
        "algo_version": "2.0.0",
        "rate_limit": rate_limit_info
    }

@app.get("/api/analyze")
async def analyze_user(username: str = Query(..., description="GitHub username to analyze")):
    username = username.strip()
    if not username:
        raise HTTPException(status_code=400, detail="Username parameter is required.")

    user_data = await fetch_user_profile(username)

    # Account age
    account_created_at = user_data.get("created_at", "")
    account_age_days = 0
    if account_created_at:
        try:
            created_dt = datetime.fromisoformat(account_created_at.replace("Z", "+00:00"))
            account_age_days = (datetime.now(timezone.utc) - created_dt).days
        except Exception:
            pass

    profile_summary = {
        "name": user_data.get("name") or user_data.get("login"),
        "bio": user_data.get("bio"),
        "avatar_url": user_data.get("avatar_url"),
        "followers": user_data.get("followers", 0),
        "following": user_data.get("following", 0),
        "public_repos": user_data.get("public_repos", 0),
        "account_age_days": account_age_days
    }

    raw_repos = await fetch_user_repos(username)
    if not raw_repos:
        return {
            "username": username,
            "developer_score": 0,
            "algo_version": "2.0.0",
            "rate_limit": rate_limit_info,
            "profile": profile_summary,
            "technology_stack": [],
            "score_breakdown": {
                "documentation": 0, "code_quality": 0, "architecture": 0,
                "testing": 0, "commit_quality": 0, "activity": 0, "cicd": 0
            },
            "portfolio_summary": {
                "portfolio_worthy": 0, "strong": 0, "needs_improvement": 0,
                "low_quality": 0, "forks": 0, "archived": 0
            },
            "security_summary": {"risk_level": "none", "total_findings": 0},
            "repos": []
        }

    # Limit analysis to top 20 repos by pushed date for performance
    repos_to_analyze = raw_repos[:20]

    async def analyze_single_repo(repo: dict) -> dict:
        owner = repo.get("owner", {}).get("login", username)
        repo_name = repo.get("name", "")
        primary_lang = repo.get("language")
        description = repo.get("description")
        is_fork = repo.get("fork", False)
        is_archived = repo.get("archived", False)

        contents_task = fetch_repo_contents(owner, repo_name)
        readme_task = fetch_repo_readme(owner, repo_name)
        commits_task = fetch_repo_commits(owner, repo_name)

        contents, readme_text, commits = await asyncio.gather(
            contents_task, readme_task, commits_task, return_exceptions=True
        )

        if isinstance(contents, Exception): contents = []
        if isinstance(readme_text, Exception): readme_text = None
        if isinstance(commits, Exception): commits = []

        # 7 Pillar Calculations
        doc_res = calculate_documentation_score(readme_text)
        code_qual_res = calculate_code_quality_score(contents, readme_text)
        arch_res = calculate_architecture_score(contents, primary_lang)
        testing_res = calculate_testing_score(contents)
        commit_res = calculate_commit_quality_score(commits)
        pushed_at = repo.get("pushed_at", "")
        act_score, recency_band = calculate_activity_score(pushed_at, commits)
        has_readme = readme_text is not None and len(readme_text.strip()) > 0
        cicd_res = calculate_cicd_score(contents, has_readme)

        # Security & Tech detection
        sec_res = analyze_security(contents)
        tech_res = detect_tech_stack(contents, primary_lang, description)
        lang_practices = analyze_language_practices(contents, primary_lang)

        final_repo_score = calculate_repo_score_v2(
            doc_res.score,
            code_qual_res.score,
            arch_res.score,
            testing_res.score,
            commit_res.score,
            act_score,
            cicd_res.score
        )

        classification = classify_portfolio_repo(
            final_repo_score, has_readme, testing_res.score >= 50, is_fork, is_archived
        )

        return {
            "name": repo_name,
            "description": description,
            "language": primary_lang,
            "stars": repo.get("stargazers_count", 0),
            "forks": repo.get("forks_count", 0),
            "is_fork": is_fork,
            "is_archived": is_archived,
            "html_url": repo.get("html_url"),
            "repo_score": final_repo_score,
            "classification": classification,
            "scores": {
                "documentation": doc_res.score,
                "code_quality": code_qual_res.score,
                "architecture": arch_res.score,
                "testing": testing_res.score,
                "commit_quality": commit_res.score if commit_res.score is not None else 100,
                "activity": act_score,
                "cicd": cicd_res.score
            },
            "recency_band": recency_band,
            "has_readme": has_readme,
            "missing_readme_sections": doc_res.failed,
            "failed_structure_signals": arch_res.failed,
            "failed_code_quality": code_qual_res.failed,
            "commit_stats": {
                "total_commits": commit_res.total_commits,
                "descriptive_pct": commit_res.descriptive_pct,
                "conventional_pct": commit_res.conventional_pct,
                "wip_count": commit_res.wip_count,
                "low_effort_messages": commit_res.low_effort_messages,
                "insights": commit_res.insights
            },
            "language_practices": {
                "language": lang_practices.language,
                "score": lang_practices.score,
                "detected": lang_practices.detected_practices,
                "missing": lang_practices.missing_practices
            },
            "security": {
                "risk_level": sec_res.risk_level,
                "score": sec_res.score,
                "findings": [
                    {
                        "severity": f.severity,
                        "finding": f.finding,
                        "file": f.file,
                        "recommendation": f.recommendation
                    } for f in sec_res.findings
                ]
            },
            "engineering_maturity": cicd_res.maturity_checklist,
            "detected_technologies": [t.name for t in tech_res.technologies],
            "last_pushed": pushed_at
        }

    repo_results = await asyncio.gather(*[analyze_single_repo(r) for r in repos_to_analyze])
    repo_results_list = list(repo_results)
    repo_results_list.sort(key=lambda r: r["repo_score"], reverse=True)

    dev_score = calculate_developer_score_v2(account_created_at, repo_results_list)

    # Compute overall profile tech stack & breakdown averages
    all_techs: dict[str, dict] = {}
    for r in repo_results_list:
        for t in r["detected_technologies"]:
            if t not in all_techs:
                all_techs[t] = {"name": t, "repo_count": 0}
            all_techs[t]["repo_count"] += 1

    tech_list = list(all_techs.values())
    tech_list.sort(key=lambda x: x["repo_count"], reverse=True)

    num_repos = max(1, len(repo_results_list))
    score_breakdown = {
        "documentation": Math_round(sum(r["scores"]["documentation"] for r in repo_results_list) / num_repos),
        "code_quality": Math_round(sum(r["scores"]["code_quality"] for r in repo_results_list) / num_repos),
        "architecture": Math_round(sum(r["scores"]["architecture"] for r in repo_results_list) / num_repos),
        "testing": Math_round(sum(r["scores"]["testing"] for r in repo_results_list) / num_repos),
        "commit_quality": Math_round(sum(r["scores"]["commit_quality"] for r in repo_results_list) / num_repos),
        "activity": Math_round(sum(r["scores"]["activity"] for r in repo_results_list) / num_repos),
        "cicd": Math_round(sum(r["scores"]["cicd"] for r in repo_results_list) / num_repos),
    }

    portfolio_summary = {
        "portfolio_worthy": sum(1 for r in repo_results_list if r["classification"] == "portfolio-worthy"),
        "strong": sum(1 for r in repo_results_list if r["classification"] == "strong"),
        "needs_improvement": sum(1 for r in repo_results_list if r["classification"] == "needs-improvement"),
        "low_quality": sum(1 for r in repo_results_list if r["classification"] == "low-quality"),
        "forks": sum(1 for r in repo_results_list if r["classification"] == "fork"),
        "archived": sum(1 for r in repo_results_list if r["classification"] == "archived"),
    }

    total_sec_findings = sum(len(r["security"]["findings"]) for r in repo_results_list)
    sec_risk = "none"
    if any(r["security"]["risk_level"] == "high" for r in repo_results_list):
        sec_risk = "high"
    elif any(r["security"]["risk_level"] == "medium" for r in repo_results_list):
        sec_risk = "medium"
    elif any(r["security"]["risk_level"] == "low" for r in repo_results_list):
        sec_risk = "low"

    return {
        "username": username,
        "developer_score": dev_score,
        "algo_version": "2.0.0",
        "rate_limit": rate_limit_info,
        "profile": profile_summary,
        "technology_stack": tech_list,
        "score_breakdown": score_breakdown,
        "portfolio_summary": portfolio_summary,
        "security_summary": {
            "risk_level": sec_risk,
            "total_findings": total_sec_findings
        },
        "repos": repo_results_list
    }

def Math_round(val):
    return int(round(val))

# Mount static files for frontend
frontend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")

    @app.get("/")
    async def read_index():
        index_file = os.path.join(frontend_path, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        return {"message": "RepoLens API v2.0 is running. Frontend index.html not found."}
