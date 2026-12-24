"""Loads the twelve department specifications from disk."""
from __future__ import annotations

import json
from pathlib import Path

from .config import DEPARTMENTS_DIR
from .models import DepartmentSpec

ORDER = [
    "programming",
    "software_architecture",
    "research_development",
    "error_analysis",
    "game_development",
    "artificial_intelligence",
    "database_engineering",
    "networking",
    "cybersecurity",
    "performance_engineering",
    "testing_qa",
    "technical_documentation",
]


class DepartmentRegistry:
    def __init__(self, directory: Path | None = None):
        self.directory = Path(directory or DEPARTMENTS_DIR)
        self._specs: dict[str, DepartmentSpec] = {}
        self.reload()

    def reload(self) -> None:
        specs: dict[str, DepartmentSpec] = {}
        for path in sorted(self.directory.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            spec = DepartmentSpec(**data)
            specs[spec.key] = spec
        missing = [k for k in ORDER if k not in specs]
        if missing:
            raise RuntimeError(f"department specs missing: {missing}")
        self._specs = specs

    def get(self, key: str) -> DepartmentSpec:
        return self._specs[key]

    def all(self) -> list[DepartmentSpec]:
        return [self._specs[k] for k in ORDER]

    def keys(self) -> list[str]:
        return list(ORDER)

    def memory_dir(self, key: str, project_dir: Path) -> Path:
        path = Path(project_dir) / "departments" / key
        path.mkdir(parents=True, exist_ok=True)
        return path
