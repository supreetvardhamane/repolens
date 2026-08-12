import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional, Any

from code_quality import calculate_code_quality_score, CodeQualityResult
from language_analysis import analyze_language_practices, LanguagePracticesResult
from cicd_analysis import calculate_cicd_score, CICDResult
from security_analysis import analyze_security, SecurityResult
from tech_detection import detect_tech_stack, TechStackResult

@dataclass
class ScoreResult:
    score: int
    passed: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)

@dataclass
class CommitAnalysisResult:
    score: Optional[int]
    total_commits: int
    descriptive_pct: int
    conventional_pct: int
    wip_count: int
    low_effort_messages: list[str] = field(default_factory=list)
    insights: list[str] = field(default_factory=list)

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

CONVENTIONAL_PREFIXES = (
    "feat", "fix", "docs", "style", "refactor", "perf", "test",
    "build", "ci", "chore", "revert"
)

LOW_EFFORT_WORDS = {
    "fix", "update", "change", "changes", "wip", "asdf", "test", "stuff", "misc", "minor"
}

def calculate_documentation_score(readme_text: Optional[str]) -> ScoreResult:
    """Calculates documentation (README) score (weight: 0.20)."""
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

    return ScoreResult(score=min(100, points), passed=passed, failed=failed)

def calculate_architecture_score(contents: list[dict], primary_language: Optional[str] = None) -> ScoreResult:
    """Calculates architecture & structure score (weight: 0.15)."""
    if not contents:
        return ScoreResult(score=0, passed=[], failed=["Has src/ or module folder", "Has .gitignore", "Has a dependency manifest", "Root isn't cluttered", "Has LICENSE"])

    item_names = [item.get("name", "") for item in contents]
    item_types = {item.get("name", ""): item.get("type", "") for item in contents}

    passed = []
    failed = []
    points = 0

    # Base structure signals (70 pts max)
    ignored_dirs = {"docs", "tests", "test", "__tests__", ".github", "assets", "examples"}
    has_module_dir = any(
        name for name, t_type in item_types.items()
        if t_type == "dir" and name.lower() not in ignored_dirs
    )
    if has_module_dir:
        points += 20
        passed.append("Has src/ or clear module folder")
    else:
        failed.append("Has src/ or clear module folder")

    if ".gitignore" in item_names:
        points += 15
        passed.append("Has .gitignore")
    else:
        failed.append("Has .gitignore")

    manifests = {"requirements.txt", "package.json", "pyproject.toml", "Pipfile", "go.mod", "Cargo.toml", "pom.xml", "build.gradle"}
    if any(m in item_names for m in manifests):
        points += 15
        passed.append("Has dependency manifest")
    else:
        failed.append("Has dependency manifest")

    if len(contents) <= 10:
        points += 10
        passed.append("Root directory uncluttered")
    else:
        failed.append("Root directory uncluttered")

    license_files = {"LICENSE", "LICENSE.md", "LICENSE.txt"}
    if any(l in item_names for l in license_files):
        points += 10
        passed.append("Has LICENSE file")
    else:
        failed.append("Has LICENSE file")

    # Language practices bonus (30 pts max)
    lang_result = analyze_language_practices(contents, primary_language)
    lang_bonus = int(round((lang_result.score / 100.0) * 30))
    points += lang_bonus
    if lang_bonus >= 20:
        passed.append(f"Strong {lang_result.language} practices")

    return ScoreResult(score=min(100, points), passed=passed, failed=failed)

def calculate_testing_score(contents: list[dict]) -> ScoreResult:
    """Calculates testing score (weight: 0.15)."""
    if not contents:
        return ScoreResult(score=0, passed=[], failed=["Has a tests folder", "Has test configuration", "Has test framework config"])

    item_names = [item.get("name", "") for item in contents]
    passed = []
    failed = []
    points = 0

    # Has test dir (+40)
    test_folders = {"tests", "test", "__tests__", "spec", "specs"}
    has_test_dir = any(name.lower() in test_folders for name in item_names)
    if has_test_dir:
        points += 40
        passed.append("Has a tests directory")
    else:
        failed.append("Has a tests directory")

    # Has test configuration (+35)
    test_configs = {"pytest.ini", "jest.config.js", "jest.config.ts", "vitest.config.ts", "vitest.config.js", "setup.cfg", "conftest.py", ".mocharc.json", "phpunit.xml"}
    if any(c in item_names for c in test_configs) or "pyproject.toml" in item_names:
        points += 35
        passed.append("Has test framework configuration")
    else:
        failed.append("Has test framework configuration")

    # Test file convention (+25)
    has_test_files = any("test" in name.lower() for name in item_names)
    if has_test_files:
        points += 25
        passed.append("Follows test naming conventions")
    else:
        failed.append("Follows test naming conventions")

    return ScoreResult(score=min(100, points), passed=passed, failed=failed)

def calculate_commit_quality_score(commits: list[dict]) -> CommitAnalysisResult:
    """Calculates multi-dimensional commit quality score (weight: 0.10)."""
    if not commits:
        return CommitAnalysisResult(
            score=None,
            total_commits=0,
            descriptive_pct=0,
            conventional_pct=0,
            wip_count=0,
            low_effort_messages=[],
            insights=["Zero commits found in repository"]
        )

    total_count = len(commits)
    low_effort_messages = []
    descriptive_count = 0
    conventional_count = 0
    wip_count = 0
    insights = []

    for c in commits:
        raw_msg = c.get("commit", {}).get("message", "")
        first_line = raw_msg.split("\n")[0].strip()
        normalized = re.sub(r"[^\w\s]", "", first_line).strip().lower()

        # Check low effort / WIP
        if normalized in LOW_EFFORT_WORDS or normalized.startswith("wip"):
            low_effort_messages.append(first_line)
            wip_count += 1

        # Check descriptive (> 15 chars and contains spaces)
        if len(first_line) >= 15 and " " in first_line:
            descriptive_count += 1

        # Check conventional commits (e.g. feat:, fix:, docs:)
        if re.match(r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\(.+\))?:", first_line, re.IGNORECASE):
            conventional_count += 1

    descriptive_pct = int(round((descriptive_count / total_count) * 100))
    conventional_pct = int(round((conventional_count / total_count) * 100))
    wip_pct = (wip_count / total_count) * 100

    # Multi-dimensional score formula
    # Start at 100
    base_score = 100
    # Penalty for WIP / low effort
    base_score -= (wip_pct * 0.8)
    # Reward for conventional commit usage
    if conventional_pct >= 50:
        base_score += 10
    # Reward for descriptive messages
    if descriptive_pct >= 70:
        base_score += 10

    final_score = max(0, min(100, int(round(base_score))))
    unique_low_effort = list(dict.fromkeys(low_effort_messages))

    if descriptive_pct >= 80:
        insights.append(f"✓ {descriptive_pct}% descriptive commit messages")
    if conventional_pct >= 50:
        insights.append(f"✓ {conventional_pct}% use conventional commit prefixes")
    if wip_count > 0:
        insights.append(f"⚠ {wip_count} low-effort / WIP commit messages detected")

    return CommitAnalysisResult(
        score=final_score,
        total_commits=total_count,
        descriptive_pct=descriptive_pct,
        conventional_pct=conventional_pct,
        wip_count=wip_count,
        low_effort_messages=unique_low_effort,
        insights=insights
    )

def calculate_activity_score(pushed_at_str: str, commits: list[dict]) -> tuple[int, str]:
    """Calculates activity score (weight: 0.05). Returns (score, recency_band)."""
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

    return band_points, band

def calculate_repo_score_v2(
    doc_score: int,
    code_quality_score: int,
    arch_score: int,
    testing_score: int,
    commit_score: Optional[int],
    activity_score: int,
    cicd_score: int
) -> int:
    """Combines 7 sub-scores into V2 aggregate repo score."""
    if commit_score is None:
        # Renormalize weights without commit score (total 0.90 -> scale up)
        score = (0.22 * doc_score +
                 0.28 * code_quality_score +
                 0.17 * arch_score +
                 0.17 * testing_score +
                 0.05 * activity_score +
                 0.11 * cicd_score)
    else:
        score = (0.20 * doc_score +
                 0.25 * code_quality_score +
                 0.15 * arch_score +
                 0.15 * testing_score +
                 0.10 * commit_score +
                 0.05 * activity_score +
                 0.10 * cicd_score)

    return max(0, min(100, int(round(score))))

def classify_portfolio_repo(repo_score: int, has_readme: bool, has_tests: bool, is_fork: bool, is_archived: bool) -> str:
    """Classifies repository into portfolio category."""
    if is_archived:
        return "archived"
    if is_fork:
        return "fork"
    if repo_score >= 80 and has_readme and has_tests:
        return "portfolio-worthy"
    if repo_score >= 65 and has_readme:
        return "strong"
    if repo_score >= 40:
        return "needs-improvement"
    return "low-quality"

def calculate_developer_score_v2(account_created_at_str: str, repos: list[dict]) -> int:
    """Calculates V2 Developer Score using top non-fork repos + bonuses."""
    if not repos:
        return 0

    # Exclude forks for primary scoring
    primary_repos = [r for r in repos if not r.get("is_fork", False) and not r.get("is_archived", False)]
    if not primary_repos:
        primary_repos = repos

    sorted_scores = sorted([r["repo_score"] for r in primary_repos], reverse=True)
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
    if sum(1 for s in sorted_scores if s > 70) >= 3:
        bonuses += 5

    # >=1 portfolio-worthy repo (+3)
    if any(r.get("classification") == "portfolio-worthy" for r in primary_repos):
        bonuses += 3

    return max(0, min(100, int(round(base_score + bonuses))))
