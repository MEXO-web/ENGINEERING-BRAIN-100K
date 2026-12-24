"""مساحة عمل لكل مهمة: لا كتابة خارجها، ونسخة من الملف قبل أي تعديل."""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path


class OutsideWorkspaceError(Exception):
    """محاولة كتابة أو قراءة خارج مساحة المهمة المصرح بها."""


class PathNotAllowedForAgent(Exception):
    """الوكيل لا يملك صلاحية الكتابة في هذا الجزء من مساحة المهمة."""


class TaskWorkspace:
    SUBDIRS = ("src", "tests", "build", "artifacts")

    def __init__(self, project_dir: Path, task_id: str):
        self.root = Path(project_dir) / "tasks" / task_id
        for sub in self.SUBDIRS:
            (self.root / sub).mkdir(parents=True, exist_ok=True)
        self.versions_dir = self.root / ".versions"
        self.versions_dir.mkdir(parents=True, exist_ok=True)

    # ---------- path guard ----------

    def resolve(self, relative: str) -> Path:
        if not relative or relative.startswith("/") or "\\" in relative:
            raise OutsideWorkspaceError(f"مسار غير مسموح: {relative!r}")
        candidate = (self.root / relative).resolve()
        root = self.root.resolve()
        if candidate != root and root not in candidate.parents:
            raise OutsideWorkspaceError(f"مسار خارج مساحة المهمة: {relative!r}")
        return candidate

    # ---------- versions ----------

    def snapshot(self, relative: str) -> dict | None:
        target = self.resolve(relative)
        if not target.exists():
            return None
        data = target.read_bytes()
        digest = hashlib.sha256(data).hexdigest()[:12]
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        backup = self.versions_dir / f"{relative.replace('/', '__')}.{stamp}.{digest}.bak"
        shutil.copy2(target, backup)
        record = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "path": relative,
            "backup": str(backup.relative_to(self.root)),
            "sha256": digest,
            "bytes": len(data),
        }
        with open(self.versions_dir / "manifest.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    def versions(self) -> list[dict]:
        manifest = self.versions_dir / "manifest.jsonl"
        if not manifest.exists():
            return []
        with open(manifest, encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]

    # ---------- writes ----------

    def write(self, relative: str, content: str, agent_id: str, allowed_prefixes: list[str]) -> dict:
        if not any(relative == p.rstrip("/") or relative.startswith(p) for p in allowed_prefixes):
            raise PathNotAllowedForAgent(
                f"{agent_id} لا يملك صلاحية الكتابة في {relative!r} (المسموح: {allowed_prefixes})"
            )
        target = self.resolve(relative)
        version = self.snapshot(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        data = content.encode("utf-8")
        target.write_bytes(data)
        return {
            "path": relative,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "version": version,
        }

    def read(self, relative: str) -> str:
        return self.resolve(relative).read_text(encoding="utf-8")

    def exists(self, relative: str) -> bool:
        try:
            return self.resolve(relative).exists()
        except OutsideWorkspaceError:
            return False

    def files(self) -> list[dict]:
        items = []
        for path in sorted(self.root.rglob("*")):
            if path.is_file() and ".versions" not in path.parts:
                data = path.read_bytes()
                items.append(
                    {
                        "path": str(path.relative_to(self.root)),
                        "bytes": len(data),
                        "sha256": hashlib.sha256(data).hexdigest(),
                    }
                )
        return items
