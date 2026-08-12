from dataclasses import dataclass, field
from typing import Optional
import re

@dataclass
class DetectedTechnology:
    name: str
    category: str           # 'backend', 'frontend', 'database', 'devops', 'testing', 'ml', 'other'
    confidence: str         # 'high', 'medium', 'low'
    detected_from: list[str] = field(default_factory=list)

@dataclass
class TechStackResult:
    technologies: list[DetectedTechnology] = field(default_factory=list)
    primary_language: Optional[str] = None
    categories: dict[str, list[str]] = field(default_factory=dict)

def detect_tech_stack(
    contents: list[dict],
    primary_language: Optional[str] = None,
    description: Optional[str] = None
) -> TechStackResult:
    tech_map: dict[str, DetectedTechnology] = {}

    def add_tech(name: str, category: str, confidence: str, source: str):
        if name in tech_map:
            if source not in tech_map[name].detected_from:
                tech_map[name].detected_from.append(source)
            if confidence == "high":
                tech_map[name].confidence = "high"
        else:
            tech_map[name] = DetectedTechnology(
                name=name,
                category=category,
                confidence=confidence,
                detected_from=[source]
            )

    item_names = {item.get("name", "") for item in contents} if contents else set()

    # 1. Primary language
    if primary_language:
        lang_cat = "backend"
        if primary_language.lower() in ["html", "css"]:
            lang_cat = "frontend"
        add_tech(primary_language, lang_cat, "high", "GitHub Primary Language")

    # 2. File extensions & manifest files
    for name in item_names:
        name_lower = name.lower()
        if name_lower == "pyproject.toml" or name_lower == "requirements.txt" or name_lower == "pipfile":
            add_tech("Python", "backend", "high", name)
        elif name_lower == "package.json":
            add_tech("Node.js", "backend", "high", name)
            add_tech("JavaScript", "frontend", "high", name)
        elif name_lower == "tsconfig.json":
            add_tech("TypeScript", "frontend", "high", name)
        elif name_lower == "pom.xml" or name_lower == "build.gradle" or name_lower == "build.gradle.kts":
            add_tech("Java", "backend", "high", name)
        elif name_lower == "go.mod":
            add_tech("Go", "backend", "high", name)
        elif name_lower == "cargo.toml":
            add_tech("Rust", "backend", "high", name)
        elif name_lower == "cmakelists.txt":
            add_tech("C/C++", "backend", "high", name)
        elif name_lower in ["dockerfile", "docker-compose.yml", "docker-compose.yaml", "compose.yml"]:
            add_tech("Docker", "devops", "high", name)
        elif name_lower == "makefile":
            add_tech("Make", "devops", "medium", name)
        elif name_lower == ".github":
            add_tech("GitHub Actions", "devops", "high", name)
        elif name_lower in ["next.config.js", "next.config.mjs"]:
            add_tech("Next.js", "frontend", "high", name)
            add_tech("React", "frontend", "high", name)
        elif name_lower in ["vite.config.ts", "vite.config.js"]:
            add_tech("Vite", "frontend", "high", name)
        elif name_lower in ["tailwind.config.js", "tailwind.config.ts"]:
            add_tech("Tailwind CSS", "frontend", "high", name)
        elif "jest.config" in name_lower:
            add_tech("Jest", "testing", "high", name)
        elif "vitest.config" in name_lower:
            add_tech("Vitest", "testing", "high", name)
        elif name_lower in ["pytest.ini", "conftest.py"]:
            add_tech("Pytest", "testing", "high", name)
        elif name_lower in ["ruff.toml", ".ruff.toml"]:
            add_tech("Ruff", "devops", "high", name)

    # 3. Description keyword scanning
    if description:
        desc_lower = description.lower()
        keyword_map = [
            ("react", "React", "frontend"),
            ("vue", "Vue.js", "frontend"),
            ("angular", "Angular", "frontend"),
            ("fastapi", "FastAPI", "backend"),
            ("django", "Django", "backend"),
            ("flask", "Flask", "backend"),
            ("express", "Express.js", "backend"),
            ("spring", "Spring Boot", "backend"),
            ("postgresql", "PostgreSQL", "database"),
            ("postgres", "PostgreSQL", "database"),
            ("mongodb", "MongoDB", "database"),
            ("redis", "Redis", "database"),
            ("mysql", "MySQL", "database"),
            ("sqlite", "SQLite", "database"),
            ("tensorflow", "TensorFlow", "ml"),
            ("pytorch", "PyTorch", "ml"),
            ("scikit-learn", "scikit-learn", "ml"),
            ("kubernetes", "Kubernetes", "devops"),
            ("aws", "AWS", "devops"),
        ]
        for kw, display_name, cat in keyword_map:
            if re.search(r"\b" + re.escape(kw) + r"\b", desc_lower):
                add_tech(display_name, cat, "medium", "Repository Description")

    tech_list = list(tech_map.values())
    categories: dict[str, list[str]] = {}
    for t in tech_list:
        categories.setdefault(t.category, []).append(t.name)

    return TechStackResult(
        technologies=tech_list,
        primary_language=primary_language,
        categories=categories
    )
