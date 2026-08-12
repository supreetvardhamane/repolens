from dataclasses import dataclass, field
from typing import Optional

@dataclass
class CICDResult:
    score: int
    passed: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    maturity_checklist: dict[str, bool] = field(default_factory=dict)

def calculate_cicd_score(contents: list[dict], has_readme: bool = True) -> CICDResult:
    if not contents:
        checklist = {
            "Version Control": True,
            "CI/CD": False,
            "Containerization": False,
            "Linting": False,
            "Formatting": False,
            "Testing": False,
            "Documentation": False,
            "Pre-commit Hooks": False
        }
        return CICDResult(
            score=0,
            passed=[],
            failed=["CI/CD pipeline", "Containerization", "Lint configuration", "Format configuration", "Test configuration", "Editor config", "Pre-commit hooks"],
            maturity_checklist=checklist
        )

    passed = []
    failed = []
    points = 0

    item_names = [item.get("name", "") for item in contents]
    item_types = {item.get("name", ""): item.get("type", "") for item in contents}

    # Signal 1: CI/CD Pipeline (+25)
    has_cicd = ".github" in item_names or any(c in item_names for c in [".gitlab-ci.yml", "Jenkinsfile", ".circleci", ".travis.yml"])
    if has_cicd:
        points += 25
        passed.append("CI/CD pipeline")
    else:
        failed.append("CI/CD pipeline")

    # Signal 2: Containerization (+20)
    has_docker = any(d in item_names for d in ["Dockerfile", "docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"])
    if has_docker:
        points += 20
        passed.append("Containerization")
    else:
        failed.append("Containerization")

    # Signal 3: Lint configuration (+15)
    lint_files = {".eslintrc", ".eslintrc.json", ".eslintrc.js", "eslint.config.js", "eslint.config.mjs", "ruff.toml", ".ruff.toml", ".flake8", ".pylintrc", ".golangci.yml", "clippy.toml"}
    has_lint = any(f in item_names for f in lint_files) or "pyproject.toml" in item_names
    if has_lint:
        points += 15
        passed.append("Lint configuration")
    else:
        failed.append("Lint configuration")

    # Signal 4: Format configuration (+10)
    fmt_files = {".prettierrc", ".prettierrc.json", "prettier.config.js", ".editorconfig", ".clang-format", "rustfmt.toml"}
    has_fmt = any(f in item_names for f in fmt_files) or "pyproject.toml" in item_names
    if has_fmt:
        points += 10
        passed.append("Format configuration")
    else:
        failed.append("Format configuration")

    # Signal 5: Test configuration (+15)
    test_files = {"pytest.ini", "setup.cfg", "conftest.py", "jest.config.js", "jest.config.ts", "vitest.config.ts", "vitest.config.js", "phpunit.xml"}
    has_test_dir = any(t in item_names for t in ["tests", "test", "__tests__"])
    has_test = has_test_dir or any(f in item_names for f in test_files)
    if has_test:
        points += 15
        passed.append("Test configuration")
    else:
        failed.append("Test configuration")

    # Signal 6: Editor config (+5)
    has_editorconfig = ".editorconfig" in item_names
    if has_editorconfig:
        points += 5
        passed.append("Editor config")
    else:
        failed.append("Editor config")

    # Signal 7: Pre-commit hooks (+10)
    has_precommit = ".pre-commit-config.yaml" in item_names
    if has_precommit:
        points += 10
        passed.append("Pre-commit hooks")
    else:
        failed.append("Pre-commit hooks")

    checklist = {
        "Version Control": True,
        "CI/CD": has_cicd,
        "Containerization": has_docker,
        "Linting": has_lint,
        "Formatting": has_fmt,
        "Testing": has_test,
        "Documentation": has_readme or "README.md" in item_names,
        "Pre-commit Hooks": has_precommit
    }

    return CICDResult(
        score=min(100, points),
        passed=passed,
        failed=failed,
        maturity_checklist=checklist
    )
