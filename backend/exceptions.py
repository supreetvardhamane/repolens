class RepoLensError(Exception):
    """Base exception for all RepoLens errors."""
    pass

class GitHubUserNotFound(RepoLensError):
    """Raised when a GitHub username does not exist (404)."""
    def __init__(self, username: str):
        self.username = username
        super().__init__(f"GitHub user '{username}' not found.")

class GitHubRateLimitExceeded(RepoLensError):
    """Raised when GitHub API rate limit is hit (403 with rate limit headers)."""
    def __init__(self, remaining: int = 0, limit: int = 5000, reset_at: str = ""):
        self.remaining = remaining
        self.limit = limit
        self.reset_at = reset_at
        super().__init__(f"GitHub API rate limit exceeded. Resets at {reset_at}.")

class GitHubAuthenticationError(RepoLensError):
    """Raised when GitHub API authentication fails (401)."""
    def __init__(self):
        super().__init__("GitHub API authentication failed. Check your GITHUB_TOKEN.")

class GitHubAPIError(RepoLensError):
    """Raised for unexpected GitHub API errors."""
    def __init__(self, status_code: int, message: str = ""):
        self.status_code = status_code
        super().__init__(f"GitHub API error (HTTP {status_code}): {message}")

class RepositoryAnalysisError(RepoLensError):
    """Raised when analysis of a specific repository fails."""
    def __init__(self, repo_name: str, reason: str = ""):
        self.repo_name = repo_name
        super().__init__(f"Failed to analyze repository '{repo_name}': {reason}")
