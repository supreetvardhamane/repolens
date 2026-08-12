import os
import base64
import httpx
from typing import Optional, Any
from datetime import datetime, timezone
from dotenv import load_dotenv

from cache import get_cache, set_cache
from exceptions import (
    GitHubUserNotFound,
    GitHubRateLimitExceeded,
    GitHubAuthenticationError,
    GitHubAPIError
)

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

# Shared client instance
_shared_client: Optional[httpx.AsyncClient] = None
rate_limit_info: dict[str, Any] = {
    "remaining": 5000 if GITHUB_TOKEN else 60,
    "limit": 5000 if GITHUB_TOKEN else 60,
    "reset_at": ""
}

def get_headers() -> dict:
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "RepoLens-App"
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return headers

async def get_client() -> httpx.AsyncClient:
    global _shared_client
    if _shared_client is None or _shared_client.is_closed:
        _shared_client = httpx.AsyncClient(timeout=10.0, headers=get_headers())
    return _shared_client

async def close_client():
    global _shared_client
    if _shared_client is not None and not _shared_client.is_closed:
        await _shared_client.aclose()
        _shared_client = None

def _update_rate_limit_info(headers: httpx.Headers):
    global rate_limit_info
    limit = headers.get("x-ratelimit-limit")
    remaining = headers.get("x-ratelimit-remaining")
    reset = headers.get("x-ratelimit-reset")

    if limit and limit.isdigit():
        rate_limit_info["limit"] = int(limit)
    if remaining and remaining.isdigit():
        rate_limit_info["remaining"] = int(remaining)
    if reset and reset.isdigit():
        try:
            reset_dt = datetime.fromtimestamp(int(reset), tz=timezone.utc)
            rate_limit_info["reset_at"] = reset_dt.isoformat()
        except Exception:
            pass

def _handle_error_response(resp: httpx.Response, username: str = ""):
    _update_rate_limit_info(resp.headers)
    if resp.status_code == 404:
        raise GitHubUserNotFound(username)
    elif resp.status_code == 401:
        raise GitHubAuthenticationError()
    elif resp.status_code == 403:
        reset_at = rate_limit_info.get("reset_at", "")
        rem = rate_limit_info.get("remaining", 0)
        lim = rate_limit_info.get("limit", 5000)
        raise GitHubRateLimitExceeded(remaining=rem, limit=lim, reset_at=reset_at)
    else:
        raise GitHubAPIError(resp.status_code, resp.text)

async def fetch_user_profile(username: str) -> Optional[dict]:
    cache_key = f"user:{username.lower()}"
    cached = get_cache(cache_key)
    if cached:
        return cached

    client = await get_client()
    url = f"https://api.github.com/users/{username}"
    resp = await client.get(url)
    _update_rate_limit_info(resp.headers)

    if resp.status_code == 200:
        data = resp.json()
        set_cache(cache_key, data)
        return data
    elif resp.status_code == 404:
        raise GitHubUserNotFound(username)
    else:
        _handle_error_response(resp, username)
        return None

async def fetch_user_repos(username: str) -> list[dict]:
    cache_key = f"repos:{username.lower()}"
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    client = await get_client()
    url = f"https://api.github.com/users/{username}/repos?per_page=100&sort=pushed"
    resp = await client.get(url)
    _update_rate_limit_info(resp.headers)

    if resp.status_code == 200:
        data = resp.json()
        set_cache(cache_key, data)
        return data
    else:
        _handle_error_response(resp, username)
        return []

async def fetch_repo_contents(owner: str, repo: str) -> list[dict]:
    cache_key = f"contents:{owner.lower()}/{repo.lower()}"
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    client = await get_client()
    url = f"https://api.github.com/repos/{owner}/{repo}/contents"
    resp = await client.get(url)
    _update_rate_limit_info(resp.headers)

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

    client = await get_client()
    url = f"https://api.github.com/repos/{owner}/{repo}/readme"
    resp = await client.get(url)
    _update_rate_limit_info(resp.headers)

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

    client = await get_client()
    url = f"https://api.github.com/repos/{owner}/{repo}/commits?per_page=30"
    resp = await client.get(url)
    _update_rate_limit_info(resp.headers)

    if resp.status_code == 200:
        data = resp.json()
        if isinstance(data, list):
            set_cache(cache_key, data)
            return data
        return []
    return []
