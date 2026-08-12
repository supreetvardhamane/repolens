from dataclasses import dataclass, field
from typing import Optional

@dataclass
class CodeQualityResult:
    score: int
    passed: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)

def calculate_code_quality_score(contents: list[dict], readme_text: Optional[str] = None) -> CodeQualityResult:
    if not contents:
        all_signals = [
            "Source organized in modules",
            "Lint configuration",
            "Format configuration",
            "Type safety indicators",
            "Lock file present",
            "Environment template (.env.example)",
            "No committed secrets (.env)"
        ]
        return CodeQualityResult(score=0, passed=[], failed=all_signals)

    passed = []
    failed = []
    points = 0

    item_names = [item.get("name", "") for item in contents]
    item_types = {item.get("name", ""): item.get("type", "") for item in contents}

    # Signal 1: Source organized in modules (+20)
    ignored_dirs = {"docs", "tests", "test", "__tests__", ".github", "assets", "examples", "node_modules", "vendor", "dist", "build"}
    has_module_dir = any(
        name for name, t_type in item_types.items()
        if t_type == "dir" and name.lower() not in ignored_dirs
    )
    if has_module_dir:
        points += 20
        passed.append("Source organized in modules")
    else:
        failed.append("Source organized in modules")

    # Signal 2: Lint configuration (+20)
    lint_files = {
        ".eslintrc", ".eslintrc.json", ".eslintrc.js", "eslint.config.js", "eslint.config.mjs",
        "ruff.toml", ".ruff.toml", ".flake8", ".pylintrc", "pylintrc", ".golangci.yml",
        ".golangci.yaml", ".clippy.toml", "clippy.toml", "checkstyle.xml", ".checkstyle"
    }
    if any(f in item_names for f in lint_files) or "pyproject.toml" in item_names:
        points += 20
        passed.append("Lint configuration")
    else:
        failed.append("Lint configuration")

    # Signal 3: Format configuration (+15)
    fmt_files = {
        ".prettierrc", ".prettierrc.json", "prettier.config.js", ".editorconfig",
        ".clang-format", "rustfmt.toml", ".rustfmt.toml"
    }
    if any(f in item_names for f in fmt_files) or "pyproject.toml" in item_names:
        points += 15
        passed.append("Format configuration")
    else:
        failed.append("Format configuration")

    # Signal 4: Type safety indicators (+15)
    type_files = {"tsconfig.json", "mypy.ini", ".mypy.ini", "py.typed", "jsconfig.json"}
    if any(f in item_names for f in type_files):
        points += 15
        passed.append("Type safety indicators")
    else:
        failed.append("Type safety indicators")

    # Signal 5: Lock file present (+15)
    lock_files = {
        "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "Pipfile.lock",
        "poetry.lock", "Cargo.lock", "go.sum", "composer.lock", "Gemfile.lock"
    }
    if any(f in item_names for f in lock_files):
        points += 15
        passed.append("Lock file present")
    else:
        failed.append("Lock file present")

    # Signal 6: Environment template (+10)
    env_templates = {".env.example", ".env.sample", ".env.template"}
    if any(f in item_names for f in env_templates):
        points += 10
        passed.append("Environment template (.env.example)")
    else:
        failed.append("Environment template (.env.example)")

    # Signal 7: No committed secrets (.env) (+5)
    if ".env" not in item_names:
        points += 5
        passed.append("No committed secrets (.env)")
    else:
        failed.append("No committed secrets (.env)")

    return CodeQualityResult(score=min(100, points), passed=passed, failed=failed)
