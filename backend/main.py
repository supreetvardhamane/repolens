import asyncio
import os
import sys
from datetime import datetime, timezone

# Ensure backend directory is in Python path regardless of execution CWD
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from github_client import (
    fetch_user_profile,
    fetch_user_repos,
    fetch_repo_contents,
    fetch_repo_readme,
    fetch_repo_commits
)
from scoring import (
    calculate_structure_score,
    calculate_readme_score,
    calculate_commit_quality_score,
    calculate_activity_score,
    calculate_repo_score,
    calculate_developer_score
)

app = FastAPI(title="RepoLens API", version="1.0.0")

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "app": "RepoLens"}

@app.get("/api/analyze")
async def analyze_user(username: str = Query(..., description="GitHub username to analyze")):
    username = username.strip()
    if not username:
        raise HTTPException(status_code=400, detail="Username parameter is required.")

    try:
        user_data = await fetch_user_profile(username)
    except Exception as e:
        raise HTTPException(status_code=403 if "rate limit" in str(e).lower() else 500, detail=str(e))

    if not user_data:
        raise HTTPException(status_code=404, detail=f"GitHub user '{username}' not found.")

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
            "algo_version": "1.0.0",
            "profile": profile_summary,
            "repos": []
        }

    # Limit to top 20 repos for performance if account has many repos
    repos_to_analyze = raw_repos[:20]

    async def analyze_single_repo(repo: dict) -> dict:
        owner = repo.get("owner", {}).get("login", username)
        repo_name = repo.get("name", "")

        contents_task = fetch_repo_contents(owner, repo_name)
        readme_task = fetch_repo_readme(owner, repo_name)
        commits_task = fetch_repo_commits(owner, repo_name)

        contents, readme_text, commits = await asyncio.gather(
            contents_task, readme_task, commits_task, return_exceptions=True
        )

        if isinstance(contents, Exception): contents = []
        if isinstance(readme_text, Exception): readme_text = None
        if isinstance(commits, Exception): commits = []

        struct_res = calculate_structure_score(contents)
        readme_res = calculate_readme_score(readme_text)
        commit_score, low_effort_list = calculate_commit_quality_score(commits)
        pushed_at = repo.get("pushed_at", "")
        act_score, recency_band = calculate_activity_score(pushed_at, commits)

        final_repo_score = calculate_repo_score(
            struct_res.score, readme_res.score, commit_score, act_score
        )

        return {
            "name": repo_name,
            "description": repo.get("description"),
            "language": repo.get("language"),
            "stars": repo.get("stargazers_count", 0),
            "forks": repo.get("forks_count", 0),
            "is_fork": repo.get("fork", False),
            "html_url": repo.get("html_url"),
            "repo_score": final_repo_score,
            "structure_score": struct_res.score,
            "readme_score": readme_res.score,
            "commit_quality_score": commit_score if commit_score is not None else 100,
            "activity_score": act_score,
            "recency_band": recency_band,
            "has_readme": readme_text is not None and len(readme_text.strip()) > 0,
            "missing_readme_sections": readme_res.failed,
            "failed_structure_signals": struct_res.failed,
            "low_effort_commits": low_effort_list,
            "last_pushed": pushed_at
        }

    repo_results = await asyncio.gather(*[analyze_single_repo(r) for r in repos_to_analyze])
    repo_results_list = list(repo_results)

    # Sort repos by repo_score descending
    repo_results_list.sort(key=lambda r: r["repo_score"], reverse=True)

    all_scores = [r["repo_score"] for r in repo_results_list]
    dev_score = calculate_developer_score(account_created_at, all_scores)

    return {
        "username": username,
        "developer_score": dev_score,
        "algo_version": "1.0.0",
        "profile": profile_summary,
        "repos": repo_results_list
    }

# Mount static files for frontend
frontend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")

    @app.get("/")
    async def read_index():
        index_file = os.path.join(frontend_path, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        return {"message": "RepoLens API is running. Frontend index.html not found."}
