import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional, Any

@dataclass
class ScoreResult:
    score: int
    passed: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)

KNOWN_TECH_KEYWORDS = {
    "react", "fastapi", "python", "node", "nodejs", "express", "postgresql",
    "postgres", "docker", "typescript", "javascript", "vue", "next.js", "nextjs",
    "tailwind", "css", "html", "mongodb", "redis", "flask", "django", "java",
    "spring", "go", "golang", "rust", "c++", "kubernetes", "aws", "gcp"
}

STRONG_COMMIT_VERBS = {
    "Add", "Implement", "Fix", "Refactor", "Optimize", "Remove",
    "Update", "Create", "Improve", "Migrate", "Rename", "Extract", "Introduce"
}

LOW_EFFORT_WORDS = {
    "fix", "update", "change", "changes", "wip", "asdf", "test", "stuff", "misc", "minor"
}

def calculate_structure_score(contents: list[dict]) -> ScoreResult:
    """Calculates per-repo structure score (weight: 0.30)"""
    if not contents:
        return ScoreResult(
            score=0,
            passed=[],
            failed=[
                "Has src/ or module folder",
                "Has a tests folder",
                "Has .gitignore",
                "Has a dependency manifest",
                "Root isn't cluttered",
                "Has LICENSE"
            ]
        )

    passed = []
    failed = []
    points = 0

    item_names = [item.get("name", "") for item in contents]
    item_types = {item.get("name", ""): item.get("type", "") for item in contents}

    # Signal 1: Has src/ or clear module folder (+25)
    ignored_dirs = {"docs", "tests", "test", "__tests__", ".github", "assets", "examples"}
    has_module_dir = any(
        name for name, t_type in item_types.items()
        if t_type == "dir" and name.lower() not in ignored_dirs
    )
    source_exts = {".py", ".js", ".ts", ".java", ".go", ".rs", ".c", ".cpp"}
    has_source_files = any(
        any(name.endswith(ext) for ext in source_exts)
        for name in item_names
    )
    if has_module_dir or has_source_files:
        points += 25
        passed.append("Has src/ or module folder")
    else:
        failed.append("Has src/ or module folder")

    # Signal 2: Has a tests folder (+20)
    test_folder_names = {"tests", "test", "__tests__"}
    has_tests = any(
        name.lower() in test_folder_names and item_types.get(name) == "dir"
        for name in item_names
    )
    if has_tests:
        points += 20
        passed.append("Has a tests folder")
    else:
        failed.append("Has a tests folder")

    # Signal 3: Has .gitignore (+10)
    if ".gitignore" in item_names:
        points += 10
        passed.append("Has .gitignore")
    else:
        failed.append("Has .gitignore")

    # Signal 4: Dependency manifest (+15)
    manifests = {"requirements.txt", "package.json", "pyproject.toml", "Pipfile", "go.mod", "Cargo.toml", "pom.xml", "build.gradle"}
    if any(m in item_names for m in manifests):
        points += 15
        passed.append("Has a dependency manifest")
    else:
        failed.append("Has a dependency manifest")

    # Signal 5: Root clutter check (+15)
    if len(contents) <= 8:
        points += 15
        passed.append("Root isn't cluttered")
    else:
        failed.append("Root isn't cluttered")

    # Signal 6: Has LICENSE (+15)
    license_files = {"LICENSE", "LICENSE.md", "LICENSE.txt"}
    if any(l in item_names for l in license_files):
        points += 15
        passed.append("Has LICENSE")
    else:
        failed.append("Has LICENSE")

    return ScoreResult(score=min(points, 100), passed=passed, failed=failed)

def calculate_readme_score(readme_text: Optional[str]) -> ScoreResult:
    """Calculates README score (weight: 0.30)"""
    if not readme_text or not readme_text.strip():
        all_signals = [
            "Title + description", "Installation/Setup instructions",
            "Usage / How to run", "Tech stack mentioned",
            "Screenshots/images", "Features list",
            "License/Contributing section", "Length sanity"
        ]
        return ScoreResult(score=0, passed=[], failed=all_signals)

    passed = []
    failed = []
    points = 0

    lines = [line.strip() for line in readme_text.splitlines() if line.strip()]

    # Signal 1: Title + description (+15)
    has_title_desc = False
    if lines and lines[0].startswith("#"):
        clean_first_200 = re.sub(r"[^\w\s]", "", readme_text[:200])
        alpha_count = sum(1 for c in clean_first_200 if c.isalpha())
        if alpha_count > 20:
            has_title_desc = True
    if has_title_desc:
        points += 15
        passed.append("Title + description")
    else:
        failed.append("Title + description")

    # Signal 2: Installation / Setup (+15)
    install_regex = r"^#+\s*(installation|setup|getting started)"
    has_install = bool(re.search(install_regex, readme_text, re.IGNORECASE | re.MULTILINE))
    if not has_install:
        # Check code block near setup
        has_install = "```" in readme_text and any(term in readme_text.lower() for term in ["install", "setup"])
    if has_install:
        points += 15
        passed.append("Installation/Setup instructions")
    else:
        failed.append("Installation/Setup instructions")

    # Signal 3: Usage / How to run (+15)
    usage_regex = r"^#+\s*(usage|how to run|running|quick start)"
    if re.search(usage_regex, readme_text, re.IGNORECASE | re.MULTILINE):
        points += 15
        passed.append("Usage / How to run")
    else:
        failed.append("Usage / How to run")

    # Signal 4: Tech stack mentioned (+15)
    tech_regex = r"^#+\s*(tech stack|built with|technologies)"
    tech_header = bool(re.search(tech_regex, readme_text, re.IGNORECASE | re.MULTILINE))
    words = set(re.findall(r"\b[a-zA-Z0-9\.\-]+\b", readme_text.lower()))
    found_keywords = len(words.intersection(KNOWN_TECH_KEYWORDS))
    if tech_header or found_keywords >= 3:
        points += 15
        passed.append("Tech stack mentioned")
    else:
        failed.append("Tech stack mentioned")

    # Signal 5: Screenshots / images (+15)
    if re.search(r"!\[.*?\]\(.*?\)", readme_text):
        points += 15
        passed.append("Screenshots/images")
    else:
        failed.append("Screenshots/images")

    # Signal 6: Features list (+10)
    features_regex = r"^#+\s*features"
    has_features_header = bool(re.search(features_regex, readme_text, re.IGNORECASE | re.MULTILINE))
    has_list_items = bool(re.search(r"(?:^[-*]\s+.*\n){3,}", readme_text, re.MULTILINE))
    if has_features_header or has_list_items:
        points += 10
        passed.append("Features list")
    else:
        failed.append("Features list")

    # Signal 7: License / Contributing (+5)
    license_contrib_regex = r"^#+\s*(license|contributing)"
    if re.search(license_contrib_regex, readme_text, re.IGNORECASE | re.MULTILINE):
        points += 5
        passed.append("License/Contributing section")
    else:
        failed.append("License/Contributing section")

    # Signal 8: Length sanity (+10)
    if len(readme_text.strip()) > 300:
        points += 10
        passed.append("Length sanity")
    else:
        failed.append("Length sanity")

    return ScoreResult(score=min(points, 100), passed=passed, failed=failed)

def calculate_commit_quality_score(commits: list[dict]) -> tuple[Optional[int], list[str]]:
    """Calculates commit quality score (weight: 0.25). Returns (score, low_effort_list)."""
    if not commits:
        return None, []

    total_count = len(commits)
    low_effort_messages = []

    for c in commits:
        raw_msg = c.get("commit", {}).get("message", "")
        first_line = raw_msg.split("\n")[0]
        normalized = re.sub(r"[^\w\s]", "", first_line).strip().lower()
        if normalized in LOW_EFFORT_WORDS:
            low_effort_messages.append(first_line)

    unique_low_effort = list(dict.fromkeys(low_effort_messages))
    low_effort_count = len(low_effort_messages)

    score = max(0, int(round(100 - (low_effort_count / total_count * 100))))
    return score, unique_low_effort

def calculate_activity_score(pushed_at_str: str, commits: list[dict]) -> tuple[int, str]:
    """Calculates activity score (weight: 0.15). Returns (score, recency_band)."""
    if not pushed_at_str:
        return 25, "Stale"

    try:
        pushed_at = datetime.fromisoformat(pushed_at_str.replace("Z", "+00:00"))
    except ValueError:
        return 25, "Stale"

    now = datetime.now(timezone.utc)
    days_since_push = (now - pushed_at).days

    if days_since_push < 30:
        band = "Active"
        band_points = 100
    elif days_since_push <= 180:
        band = "Cooling"
        band_points = 60
    else:
        band = "Stale"
        band_points = 25

    # Frequency adjustment
    adj = 0
    if len(commits) >= 2:
        try:
            dates = []
            for c in commits:
                d_str = c.get("commit", {}).get("author", {}).get("date") or c.get("commit", {}).get("committer", {}).get("date")
                if d_str:
                    dates.append(datetime.fromisoformat(d_str.replace("Z", "+00:00")))
            if len(dates) >= 2:
                dates.sort()
                days_span = max(1, (dates[-1] - dates[0]).days)
                commits_per_month = (len(dates) / days_span) * 30.0
                if commits_per_month >= 4:
                    adj = 15
                elif commits_per_month < 0.5:
                    adj = -15
        except Exception:
            pass

    final_score = max(0, min(100, band_points + adj))
    return final_score, band

def calculate_repo_score(
    structure_score: int,
    readme_score: int,
    commit_quality_score: Optional[int],
    activity_score: int
) -> int:
    """Combines sub-scores into an aggregate repo score with weight renormalization for 0-commit repos."""
    if commit_quality_score is None:
        score = 0.40 * structure_score + 0.40 * readme_score + 0.20 * activity_score
    else:
        score = 0.30 * structure_score + 0.30 * readme_score + 0.25 * commit_quality_score + 0.15 * activity_score

    return max(0, min(100, int(round(score))))

def calculate_developer_score(account_created_at_str: str, repos_scores: list[int]) -> int:
    """Calculates overall Developer Score over top N repos plus account age & high-quality bonuses."""
    if not repos_scores:
        return 0

    sorted_scores = sorted(repos_scores, reverse=True)
    top_n = sorted_scores[:5]
    base_score = sum(top_n) / len(top_n)

    bonuses = 0
    # Account age > 1 year (+5)
    if account_created_at_str:
        try:
            created_at = datetime.fromisoformat(account_created_at_str.replace("Z", "+00:00"))
            now = datetime.now(timezone.utc)
            if (now - created_at).days > 365:
                bonuses += 5
        except Exception:
            pass

    # >=3 repos score above 70 (+5)
    if sum(1 for s in repos_scores if s > 70) >= 3:
        bonuses += 5

    return max(0, min(100, int(round(base_score + bonuses))))
