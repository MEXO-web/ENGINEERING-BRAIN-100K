"""تسليم نتيجة المهمة: حزمة واحدة فيها الملفات والأدلة والحكم."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from .interface import DepartmentResult
from .workspace import TaskWorkspace


def build_handoff(record: dict, result: DepartmentResult, workspace: TaskWorkspace) -> dict:
    package = {
        "task_id": record["task_id"],
        "project": record["project"],
        "request": record["request"],
        "department": result.department,
        "state": record["state"],
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "attempts": result.attempts,
        "files": workspace.files(),
        "review": result.review,
        "tests": result.tests,
        "notes": result.notes,
        "agents_used": result.agents_used,
        "how_to_use": {
            "source": "src/main.cpp أو src/main.py داخل مجلد المهمة",
            "build": (result.tests or {}).get("build_command", ""),
            "run": (result.tests or {}).get("run_command", ""),
        },
    }
    workspace.write("artifacts/handoff.json", json.dumps(package, ensure_ascii=False, indent=2),
                    "runtime.handoff", ["artifacts/"])
    return package
