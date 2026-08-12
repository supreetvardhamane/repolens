from dataclasses import dataclass, field
from typing import Optional

@dataclass
class LanguagePracticesResult:
    language: str
    score: int
    detected_practices: list[str] = field(default_factory=list)
    missing_practices: list[str] = field(default_factory=list)

def detect_python_practices(item_names: set[str], item_types: dict[str, str]) -> LanguagePracticesResult:
    passed = []
    failed = []
    points = 0

    checks = [
        ("pyproject.toml", 15, "pyproject.toml configuration"),
        ("requirements.txt", 10, "Dependency manifest (requirements.txt / Pipfile)", lambda names: "requirements.txt" in names or "Pipfile" in names),
        ("pytest", 15, "Test suite setup (pytest / tests folder)", lambda names: any(t in names for t in ["tests", "test", "__tests__"]) or "pytest.ini" in names or "conftest.py" in names),
        ("ruff", 10, "Linter configuration (ruff / flake8)", lambda names: any(r in names for r in ["ruff.toml", ".ruff.toml", ".flake8", ".pylintrc"])),
        ("mypy", 10, "Type hint checking (mypy / py.typed)", lambda names: any(m in names for m in ["mypy.ini", ".mypy.ini", "py.typed"])),
        ("setup", 5, "Package setup (setup.py / setup.cfg)", lambda names: "setup.py" in names or "setup.cfg" in names),
        ("init", 5, "Module package structure (__init__.py / src)", lambda names: "src" in names or "__init__.py" in names),
        ("python-version", 5, ".python-version pin", lambda names: ".python-version" in names),
        ("Makefile", 5, "Makefile automation", lambda names: "Makefile" in names),
        ("tox", 5, "Environment matrix config (tox.ini)", lambda names: "tox.ini" in names),
    ]

    for key, pts, label, *custom in checks:
        condition = custom[0](item_names) if custom else (key in item_names)
        if condition:
            points += pts
            passed.append(label)
        else:
            failed.append(label)

    return LanguagePracticesResult(
        language="Python",
        score=min(100, points),
        detected_practices=passed,
        missing_practices=failed
    )

def detect_js_ts_practices(item_names: set[str], item_types: dict[str, str]) -> LanguagePracticesResult:
    passed = []
    failed = []
    points = 0

    checks = [
        ("package.json", 10, "package.json manifest"),
        ("tsconfig.json", 15, "TypeScript configuration (tsconfig.json)", lambda names: "tsconfig.json" in names or "jsconfig.json" in names),
        ("eslint", 10, "ESLint configuration", lambda names: any(e in names for e in [".eslintrc", ".eslintrc.json", ".eslintrc.js", "eslint.config.js", "eslint.config.mjs"])),
        ("prettier", 10, "Prettier configuration", lambda names: any(p in names for p in [".prettierrc", ".prettierrc.json", "prettier.config.js"])),
        ("jest", 15, "Testing framework (Jest / Vitest)", lambda names: any(j in names for j in ["jest.config.js", "jest.config.ts", "vitest.config.ts", "vitest.config.js"])),
        ("src", 10, "Source directory structure (src/)", lambda names: "src" in names),
        ("lockfile", 10, "Package lockfile (package-lock.json / yarn.lock / pnpm-lock.yaml)", lambda names: any(l in names for l in ["package-lock.json", "yarn.lock", "pnpm-lock.yaml"])),
        ("node-version", 5, "Node version pin (.nvmrc / .node-version)", lambda names: ".nvmrc" in names or ".node-version" in names),
        ("bundler", 10, "Bundler / Framework config (Vite / Next / Webpack)", lambda names: any(b in names for b in ["vite.config.ts", "vite.config.js", "next.config.js", "next.config.mjs", "webpack.config.js"])),
        (".env.example", 5, "Environment template (.env.example)", lambda names: ".env.example" in names or ".env.sample" in names),
    ]

    for key, pts, label, *custom in checks:
        condition = custom[0](item_names) if custom else (key in item_names)
        if condition:
            points += pts
            passed.append(label)
        else:
            failed.append(label)

    is_ts = "tsconfig.json" in item_names or any(n.endswith(".ts") or n.endswith(".tsx") for n in item_names)
    lang_name = "TypeScript" if is_ts else "JavaScript"

    return LanguagePracticesResult(
        language=lang_name,
        score=min(100, points),
        detected_practices=passed,
        missing_practices=failed
    )

def detect_java_practices(item_names: set[str], item_types: dict[str, str]) -> LanguagePracticesResult:
    passed = []
    failed = []
    points = 0

    checks = [
        ("build", 20, "Build automation (pom.xml / build.gradle)", lambda names: "pom.xml" in names or "build.gradle" in names or "build.gradle.kts" in names),
        ("src", 15, "Source tree (src/)", lambda names: "src" in names),
        (".editorconfig", 10, ".editorconfig file"),
        ("checkstyle", 10, "Checkstyle / Linter config", lambda names: "checkstyle.xml" in names or ".checkstyle" in names),
        ("Dockerfile", 10, "Containerization (Dockerfile)"),
        ("gradlew", 10, "Wrapper script (gradlew / mvnw)", lambda names: "gradlew" in names or "mvnw" in names),
        (".github", 10, "CI/CD setup (.github/)"),
        ("README.md", 5, "Project documentation (README.md)"),
    ]

    for key, pts, label, *custom in checks:
        condition = custom[0](item_names) if custom else (key in item_names)
        if condition:
            points += pts
            passed.append(label)
        else:
            failed.append(label)

    return LanguagePracticesResult(
        language="Java",
        score=min(100, points),
        detected_practices=passed,
        missing_practices=failed
    )

def detect_go_practices(item_names: set[str], item_types: dict[str, str]) -> LanguagePracticesResult:
    passed = []
    failed = []
    points = 0

    checks = [
        ("go.mod", 20, "Go modules (go.mod)"),
        ("go.sum", 10, "Checksum lockfile (go.sum)"),
        ("cmd", 15, "Command binaries directory (cmd/)"),
        ("internal", 15, "Internal packages directory (internal/)"),
        ("pkg", 10, "Library package directory (pkg/)"),
        ("Makefile", 10, "Makefile automation"),
        ("golangci", 10, "Linter configuration (.golangci.yml)", lambda names: ".golangci.yml" in names or ".golangci.yaml" in names),
        ("Dockerfile", 10, "Containerization (Dockerfile)"),
    ]

    for key, pts, label, *custom in checks:
        condition = custom[0](item_names) if custom else (key in item_names)
        if condition:
            points += pts
            passed.append(label)
        else:
            failed.append(label)

    return LanguagePracticesResult(
        language="Go",
        score=min(100, points),
        detected_practices=passed,
        missing_practices=failed
    )

def detect_rust_practices(item_names: set[str], item_types: dict[str, str]) -> LanguagePracticesResult:
    passed = []
    failed = []
    points = 0

    checks = [
        ("Cargo.toml", 20, "Cargo manifest (Cargo.toml)"),
        ("Cargo.lock", 10, "Cargo lockfile (Cargo.lock)"),
        ("src", 15, "Source directory (src/)"),
        ("tests", 15, "Integration tests (tests/)"),
        ("clippy", 10, "Clippy linter config", lambda names: "clippy.toml" in names or ".clippy.toml" in names),
        ("rustfmt", 10, "Rustfmt config", lambda names: "rustfmt.toml" in names or ".rustfmt.toml" in names),
        ("benches", 10, "Benchmarks directory (benches/)"),
        ("examples", 5, "Examples directory (examples/)"),
    ]

    for key, pts, label, *custom in checks:
        condition = custom[0](item_names) if custom else (key in item_names)
        if condition:
            points += pts
            passed.append(label)
        else:
            failed.append(label)

    return LanguagePracticesResult(
        language="Rust",
        score=min(100, points),
        detected_practices=passed,
        missing_practices=failed
    )

def detect_cpp_practices(item_names: set[str], item_types: dict[str, str]) -> LanguagePracticesResult:
    passed = []
    failed = []
    points = 0

    checks = [
        ("build", 20, "Build system (CMakeLists.txt / Makefile)", lambda names: "CMakeLists.txt" in names or "Makefile" in names),
        ("include", 15, "Headers directory (include/)"),
        ("src", 15, "Source directory (src/)"),
        ("tests", 15, "Test suite (tests/ / test/)", lambda names: "tests" in names or "test" in names),
        (".clang-format", 10, "Formatter config (.clang-format)"),
        (".clang-tidy", 10, "Linter config (.clang-tidy)"),
        ("package", 10, "Package manager config (conanfile.txt / vcpkg.json)", lambda names: "conanfile.txt" in names or "vcpkg.json" in names),
    ]

    for key, pts, label, *custom in checks:
        condition = custom[0](item_names) if custom else (key in item_names)
        if condition:
            points += pts
            passed.append(label)
        else:
            failed.append(label)

    return LanguagePracticesResult(
        language="C/C++",
        score=min(100, points),
        detected_practices=passed,
        missing_practices=failed
    )

def analyze_language_practices(contents: list[dict], primary_language: Optional[str] = None) -> LanguagePracticesResult:
    if not contents:
        return LanguagePracticesResult(language=primary_language or "Unknown", score=0, detected_practices=[], missing_practices=["Repository contents empty"])

    item_names = {item.get("name", "") for item in contents}
    item_types = {item.get("name", ""): item.get("type", "") for item in contents}

    lang = (primary_language or "").lower()

    if "python" in lang or "pyproject.toml" in item_names or "requirements.txt" in item_names:
        return detect_python_practices(item_names, item_types)
    elif any(l in lang for l in ["javascript", "typescript", "node"]) or "package.json" in item_names or "tsconfig.json" in item_names:
        return detect_js_ts_practices(item_names, item_types)
    elif "java" in lang or "pom.xml" in item_names or "build.gradle" in item_names:
        return detect_java_practices(item_names, item_types)
    elif "go" in lang or "go.mod" in item_names:
        return detect_go_practices(item_names, item_types)
    elif "rust" in lang or "Cargo.toml" in item_names:
        return detect_rust_practices(item_names, item_types)
    elif any(l in lang for l in ["c++", "c", "cpp"]) or "CMakeLists.txt" in item_names:
        return detect_cpp_practices(item_names, item_types)

    # General fallback
    passed = []
    failed = []
    points = 0
    if "src" in item_names:
        points += 30
        passed.append("Has src/ directory")
    else:
        failed.append("Has src/ directory")

    if any(m in item_names for m in ["Makefile", "CMakeLists.txt", "package.json", "pyproject.toml", "Cargo.toml", "go.mod"]):
        points += 40
        passed.append("Has build/manifest file")
    else:
        failed.append("Has build/manifest file")

    if any(t in item_names for t in ["tests", "test", "__tests__"]):
        points += 30
        passed.append("Has test directory")
    else:
        failed.append("Has test directory")

    return LanguagePracticesResult(
        language=primary_language or "Generic",
        score=points,
        detected_practices=passed,
        missing_practices=failed
    )
