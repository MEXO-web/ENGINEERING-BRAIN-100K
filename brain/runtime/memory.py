"""ذاكرة مستقلة لكل قسم. لا قسم يقرأ أو يكتب ذاكرة قسم آخر."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

KINDS = {"decision", "problem", "solution", "note", "consultation"}


class DepartmentMemoryError(Exception):
    """محاولة وصول لذاكرة قسم آخر."""


class DepartmentMemory:
    def __init__(self, project_dir: Path, department_key: str, acting_department: str):
        if department_key != acting_department:
            raise DepartmentMemoryError(
                f"{acting_department} لا يملك صلاحية الوصول إلى ذاكرة {department_key}"
            )
        self.department_key = department_key
        self.root = Path(project_dir) / "departments" / department_key
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "memory.jsonl"

    def add(self, kind: str, text: str, task_id: str = "", refs: dict | None = None) -> dict:
        if kind not in KINDS:
            raise ValueError(f"نوع ذاكرة غير معروف: {kind}")
        record = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "department": self.department_key,
            "kind": kind,
            "text": text,
            "task_id": task_id,
            "refs": refs or {},
        }
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    def records(self) -> list[dict]:
        if not self.path.exists():
            return []
        with open(self.path, encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]


def open_memory(project_dir: Path, department_key: str, acting_department: str) -> DepartmentMemory:
    return DepartmentMemory(project_dir, department_key, acting_department)
