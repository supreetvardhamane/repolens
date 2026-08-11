import unittest
from datetime import datetime, timezone, timedelta
from scoring import (
    calculate_structure_score,
    calculate_readme_score,
    calculate_commit_quality_score,
    calculate_activity_score,
    calculate_repo_score,
    calculate_developer_score
)

class TestScoringAlgorithm(unittest.TestCase):

    # 1. Structure Score Tests
    def test_structure_score_empty(self):
        result = calculate_structure_score([])
        self.assertEqual(result.score, 0)
        self.assertEqual(len(result.failed), 6)

    def test_structure_score_perfect(self):
        contents = [
            {"name": "src", "type": "dir"},
            {"name": "tests", "type": "dir"},
            {"name": ".gitignore", "type": "file"},
            {"name": "requirements.txt", "type": "file"},
            {"name": "LICENSE", "type": "file"},
            {"name": "main.py", "type": "file"}
        ]
        result = calculate_structure_score(contents)
        self.assertEqual(result.score, 100)
        self.assertEqual(len(result.passed), 6)
        self.assertEqual(len(result.failed), 0)

    # 2. README Score Tests
    def test_readme_score_none_or_empty(self):
        result_none = calculate_readme_score(None)
        self.assertEqual(result_none.score, 0)
        result_empty = calculate_readme_score("   ")
        self.assertEqual(result_empty.score, 0)

    def test_readme_score_full(self):
        full_readme = """# Sample Project
This is a full-featured sample repository demonstrating clear documentation principles.

## Installation
```bash
pip install -r requirements.txt
```

## Usage
Run the application using Python 3:
```bash
python main.py
```

## Tech Stack
Built with Python, FastAPI, React, PostgreSQL, and Docker.

## Features
- Feature 1: Fast asynchronous I/O
- Feature 2: Clean structure
- Feature 3: Full test suite

![Demo Screenshot](https://example.com/screenshot.png)

## License
MIT License
"""
        result = calculate_readme_score(full_readme)
        self.assertEqual(result.score, 100)

    # 3. Commit Quality Score Tests
    def test_commit_quality_empty(self):
        score, low_effort = calculate_commit_quality_score([])
        self.assertIsNone(score)
        self.assertEqual(low_effort, [])

    def test_commit_quality_mixed(self):
        commits = [
            {"commit": {"message": "fix"}},
            {"commit": {"message": "update"}},
            {"commit": {"message": "Add new authentication middleware for API routes"}},
            {"commit": {"message": "Refactor database caching helper functions"}}
        ]
        score, low_effort = calculate_commit_quality_score(commits)
        self.assertEqual(score, 50)
        self.assertIn("fix", low_effort)
        self.assertIn("update", low_effort)

    # 4. Activity Score Tests
    def test_activity_score_active(self):
        now_iso = datetime.now(timezone.utc).isoformat()
        score, band = calculate_activity_score(now_iso, [])
        self.assertEqual(band, "Active")
        self.assertEqual(score, 100)

    def test_activity_score_stale(self):
        old_date = (datetime.now(timezone.utc) - timedelta(days=200)).isoformat()
        score, band = calculate_activity_score(old_date, [])
        self.assertEqual(band, "Stale")
        self.assertEqual(score, 25)

    # 5. Repo Score & Renormalization Tests
    def test_repo_score_standard(self):
        # 0.30*100 + 0.30*100 + 0.25*100 + 0.15*100 = 100
        score = calculate_repo_score(100, 100, 100, 100)
        self.assertEqual(score, 100)

    def test_repo_score_renormalized(self):
        # 0 commit repo: 0.40*80 + 0.40*80 + 0.20*60 = 32 + 32 + 12 = 76
        score = calculate_repo_score(80, 80, None, 60)
        self.assertEqual(score, 76)

    # 6. Developer Score Tests
    def test_developer_score_aggregation(self):
        # 4 repos scoring 80, 80, 80, 80 with account age > 1 yr (+5) and >=3 repos > 70 (+5)
        old_acc = (datetime.now(timezone.utc) - timedelta(days=400)).isoformat()
        repos = [80, 80, 80, 80]
        dev_score = calculate_developer_score(old_acc, repos)
        self.assertEqual(dev_score, 90)

if __name__ == "__main__":
    unittest.main()
