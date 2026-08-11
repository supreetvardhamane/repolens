import os
import base64
import httpx
from typing import Optional, Any
from dotenv import load_dotenv

from cache import get_cache, set_cache

# Search for .env in backend/ or root directory
env_path_backend = os.path.join(os.path.dirname(__file__), ".env")
env_path_root = os.path.join(os.path.dirname(__file__), "..", ".env")

if os.path.exists(env_path_backend):
    load_dotenv(dotenv_path=env_path_backend)
elif os.path.exists(env_path_root):
    load_dotenv(dotenv_path=env_path_root)
else:
    load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

def get_headers() -> dict:
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "RepoLens-App"
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return headers

async def fetch_user_profile(username: str) -> Optional[dict]:
    cache_key = f"user:{username.lower()}"
    cached = get_cache(cache_key)
    if cached:
        return cached

    url = f"https://api.github.com/users/{username}"
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(url, headers=get_headers())
        if resp.status_code == 200:
            data = resp.json()
            set_cache(cache_key, data)
            return data
        elif resp.status_code == 404:
            return None
        elif resp.status_code == 403:
            raise Exception("GitHub API rate limit exceeded. Set a GITHUB_TOKEN in backend/.env to fix this.")
        else:
            resp.raise_for_status()

async def fetch_user_repos(username: str) -> list[dict]:
    cache_key = f"repos:{username.lower()}"
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    url = f"https://api.github.com/users/{username}/repos?per_page=100&sort=pushed"
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(url, headers=get_headers())
        if resp.status_code == 200:
            data = resp.json()
            set_cache(cache_key, data)
            return data
        elif resp.status_code == 403:
            raise Exception("GitHub API rate limit exceeded. Set a GITHUB_TOKEN in backend/.env.")
        else:
            return []

async def fetch_repo_contents(owner: str, repo: str) -> list[dict]:
    cache_key = f"contents:{owner.lower()}/{repo.lower()}"
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    url = f"https://api.github.com/repos/{owner}/{repo}/contents"
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(url, headers=get_headers())
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list):
                set_cache(cache_key, data)
                return data
            return []
        return []

async def fetch_repo_readme(owner: str, repo: str) -> Optional[str]:
    cache_key = f"readme:{owner.lower()}/{repo.lower()}"
    cached = get_cache(cache_key)
    if cached is not None:
        return cached.get("content") if isinstance(cached, dict) else cached

    url = f"https://api.github.com/repos/{owner}/{repo}/readme"
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(url, headers=get_headers())
        if resp.status_code == 200:
            data = resp.json()
            raw_b64 = data.get("content", "")
            try:
                decoded = base64.b64decode(raw_b64).decode("utf-8", errors="ignore")
                set_cache(cache_key, {"content": decoded})
                return decoded
            except Exception:
                return None
        return None

async def fetch_repo_commits(owner: str, repo: str) -> list[dict]:
    cache_key = f"commits:{owner.lower()}/{repo.lower()}"
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    url = f"https://api.github.com/repos/{owner}/{repo}/commits?per_page=30"
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(url, headers=get_headers())
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list):
                set_cache(cache_key, data)
                return data
            return []
        return []
