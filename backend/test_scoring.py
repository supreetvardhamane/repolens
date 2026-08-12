import unittest
from datetime import datetime, timezone, timedelta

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
from language_analysis import analyze_language_practices
from cicd_analysis import calculate_cicd_score
from security_analysis import analyze_security
from tech_detection import detect_tech_stack
from exceptions import GitHubUserNotFound, GitHubRateLimitExceeded

class TestV2ScoringEngine(unittest.TestCase):

    # 1. Documentation Score Tests
    def test_doc_score_none_or_empty(self):
        res_none = calculate_documentation_score(None)
        self.assertEqual(res_none.score, 0)
        res_empty = calculate_documentation_score("   ")
        self.assertEqual(res_empty.score, 0)

    def test_doc_score_full(self):
        readme = """# Sample Project
This is a full-featured sample repository demonstrating documentation.

## Installation
```bash
pip install -r requirements.txt
```

## Usage
```bash
python main.py
```

## Tech Stack
Built with Python, FastAPI, React, PostgreSQL, Docker.

## Features
- Feature 1: Fast asynchronous I/O
- Feature 2: Clean structure
- Feature 3: Full test suite

![Screenshot](https://example.com/demo.png)

## License
MIT License
"""
        res = calculate_documentation_score(readme)
        self.assertEqual(res.score, 100)

    # 2. Code Quality Tests
    def test_code_quality_empty(self):
        res = calculate_code_quality_score([])
        self.assertEqual(res.score, 0)

    def test_code_quality_perfect(self):
        contents = [
            {"name": "src", "type": "dir"},
            {"name": ".eslintrc.json", "type": "file"},
            {"name": ".prettierrc", "type": "file"},
            {"name": "tsconfig.json", "type": "file"},
            {"name": "package-lock.json", "type": "file"},
            {"name": ".env.example", "type": "file"}
        ]
        res = calculate_code_quality_score(contents)
        self.assertEqual(res.score, 100)

    def test_code_quality_committed_secret(self):
        contents = [
            {"name": ".env", "type": "file"}
        ]
        res = calculate_code_quality_score(contents)
        self.assertIn("No committed secrets (.env)", res.failed)

    # 3. Language Practices Tests
    def test_python_language_practices(self):
        contents = [
            {"name": "pyproject.toml", "type": "file"},
            {"name": "requirements.txt", "type": "file"},
            {"name": "tests", "type": "dir"},
            {"name": "ruff.toml", "type": "file"},
            {"name": "mypy.ini", "type": "file"},
            {"name": "src", "type": "dir"}
        ]
        res = analyze_language_practices(contents, "Python")
        self.assertEqual(res.language, "Python")
        self.assertGreaterEqual(res.score, 60)

    # 4. CI/CD Analysis Tests
    def test_cicd_analysis(self):
        contents = [
            {"name": ".github", "type": "dir"},
            {"name": "Dockerfile", "type": "file"},
            {"name": ".editorconfig", "type": "file"}
        ]
        res = calculate_cicd_score(contents)
        self.assertTrue(res.maturity_checklist["CI/CD"])
        self.assertTrue(res.maturity_checklist["Containerization"])

    # 5. Security Analysis Tests
    def test_security_analysis_findings(self):
        contents = [
            {"name": ".env", "type": "file"},
            {"name": "id_rsa", "type": "file"}
        ]
        res = analyze_security(contents)
        self.assertEqual(res.risk_level, "high")
        self.assertEqual(len(res.findings), 2)

    # 6. Tech Detection Tests
    def test_tech_detection(self):
        contents = [
            {"name": "pyproject.toml", "type": "file"},
            {"name": "Dockerfile", "type": "file"}
        ]
        res = detect_tech_stack(contents, "Python", "A FastAPI web application")
        tech_names = [t.name for t in res.technologies]
        self.assertIn("Python", tech_names)
        self.assertIn("Docker", tech_names)
        self.assertIn("FastAPI", tech_names)

    # 7. Commit Quality Tests
    def test_commit_quality_multidimensional(self):
        commits = [
            {"commit": {"message": "feat(api): add new authentication endpoint"}},
            {"commit": {"message": "fix(db): resolve database connection leak"}},
            {"commit": {"message": "docs: update installation instructions in README"}},
            {"commit": {"message": "wip"}}
        ]
        res = calculate_commit_quality_score(commits)
        self.assertEqual(res.total_commits, 4)
        self.assertEqual(res.wip_count, 1)
        self.assertGreaterEqual(res.conventional_pct, 75)

    # 8. Portfolio Classification Tests
    def test_portfolio_classification(self):
        self.assertEqual(classify_portfolio_repo(85, True, True, False, False), "portfolio-worthy")
        self.assertEqual(classify_portfolio_repo(70, True, False, False, False), "strong")
        self.assertEqual(classify_portfolio_repo(50, False, False, False, False), "needs-improvement")
        self.assertEqual(classify_portfolio_repo(90, True, True, True, False), "fork")

    # 9. Aggregate Scores & Developer Score V2
    def test_developer_score_v2(self):
        old_acc = (datetime.now(timezone.utc) - timedelta(days=400)).isoformat()
        repos = [
            {"repo_score": 85, "classification": "portfolio-worthy", "is_fork": False, "is_archived": False},
            {"repo_score": 80, "classification": "strong", "is_fork": False, "is_archived": False},
            {"repo_score": 75, "classification": "strong", "is_fork": False, "is_archived": False}
        ]
        dev_score = calculate_developer_score_v2(old_acc, repos)
        self.assertGreaterEqual(dev_score, 85)

    # 10. Exception Hierarchy Tests
    def test_custom_exceptions(self):
        err = GitHubUserNotFound("invalid_user_xyz")
        self.assertEqual(err.username, "invalid_user_xyz")
        self.assertIn("invalid_user_xyz", str(err))

if __name__ == "__main__":
    unittest.main()
