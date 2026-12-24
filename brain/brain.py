"""The central brain: understands a request, classifies it, routes it, follows it and delivers it.

Stage one scope: routing and operation logging. The departments do not execute yet; a routed task
is recorded with status "routed" and the departments that were not invoked are named explicitly.
"""
from __future__ import annotations

import json
import secrets
from datetime import datetime, timezone
from pathlib import Path

from .audit import AuditLog
from .classifier import Classifier
from .config import AUDIT_FILE, PROJECTS_DIR, ensure_dirs, routing_config
from .departments import DepartmentRegistry
from .models import RouteDecision
from .router import Router


class CentralBrain:
    def __init__(self, root: Path | None = None):
        ensure_dirs()
        self.projects_dir = Path(root) / "projects" if root else PROJECTS_DIR
        self.projects_dir.mkdir(parents=True, exist_ok=True)
        audit_path = Path(root) / "logs" / "audit.jsonl" if root else AUDIT_FILE
        self.audit = AuditLog(audit_path)
        self.registry = DepartmentRegistry()
        self.config = routing_config()
        self.classifier = Classifier(self.registry, self.config)
        self.router = Router(self.registry, self.classifier, self.config)

    # ---------- helpers ----------

    def _task_id(self) -> str:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        return f"T-{stamp}-{secrets.token_hex(2)}"

    def _project_dir(self, project: str) -> Path:
        safe = "".join(ch for ch in project if ch.isalnum() or ch in "-_") or "default"
        path = self.projects_dir / safe / "tasks"
        path.mkdir(parents=True, exist_ok=True)
        return path

    # ---------- public API ----------

    def decide(self, text: str) -> RouteDecision:
        return self.router.route(text)

    def handle(self, text: str, project: str = "default", actor: str = "brain.central") -> dict:
        task_id = self._task_id()
        created = datetime.now(timezone.utc).isoformat(timespec="seconds")
        record: dict = {
            "task_id": task_id,
            "created_at": created,
            "project": project,
            "request": text,
            "actor": actor,
            "status": "received",
            "departments_invoked": [],
            "departments_not_invoked": self.registry.keys(),
            "execution_log": [],
        }
        self.audit.write(actor, "request_received", "ok", task_id=task_id, project=project,
                         chars=len(text or ""))

        decision = self.router.route(text)
        self.audit.write(
            actor,
            "classification",
            "ok",
            task_id=task_id,
            top=decision.classification.department,
            score=decision.classification.score,
            ranked=[[d, s] for d, s in decision.classification.ranked[:4]],
        )

        if decision.kind == "unrouted":
            record["status"] = "refused"
            record["route"] = decision.to_dict()
            record["delivery"] = {
                "summary_ar": "لم يتم توجيه الطلب: لا يوجد دليل كافٍ يحدد القسم المسؤول.",
            }
            self.audit.write(actor, "routing_refused", "refused", task_id=task_id,
                             reason="no_evidence")
            return self._save(record, project)

        invoked = [step["department"] for step in decision.steps]
        not_invoked = [key for key in self.registry.keys() if key not in invoked]
        record["status"] = "routed"
        record["route"] = decision.to_dict()
        record["departments_invoked"] = invoked
        record["departments_not_invoked"] = not_invoked
        record["execution_log"].append(
            {
                "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "stage": "routing",
                "detail": f"{decision.kind} -> {', '.join(invoked)}",
            }
        )
        record["delivery"] = {
            "summary_ar": (
                f"الطلب موجّه إلى {decision.primary}. "
                + (
                    f"الاستشارة المطلوبة من: {', '.join(c['department'] for c in decision.consultations)}. "
                    if decision.consultations else ""
                )
                + "التنفيذ داخل الأقسام لم يُبنَ بعد، فالمهمة محفوظة بحالة «موجّهة» فقط."
            ),
            "executed": False,
            "note": "stage_one: routing only",
        }
        self.audit.write(actor, "route_decision", "ok", task_id=task_id, kind=decision.kind,
                         primary=decision.primary, invoked=invoked, consultations=[
                             c["department"] for c in decision.consultations])
        return self._save(record, project)

    def _save(self, record: dict, project: str) -> dict:
        path = self._project_dir(project) / f"{record['task_id']}.json"
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.audit.write("brain.central", "task_saved", "ok", task_id=record["task_id"],
                         path=str(path), status=record["status"])
        record["task_file"] = str(path)
        return record

    def load_task(self, task_id: str, project: str = "default") -> dict:
        path = self._project_dir(project) / f"{task_id}.json"
        if not path.exists():
            raise FileNotFoundError(f"no such task: {task_id} in project {project}")
        return json.loads(path.read_text(encoding="utf-8"))

    def list_tasks(self, project: str = "default") -> list[dict]:
        directory = self._project_dir(project)
        tasks = []
        for path in sorted(directory.glob("T-*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            tasks.append(
                {
                    "task_id": data["task_id"],
                    "created_at": data["created_at"],
                    "status": data["status"],
                    "request": data["request"][:80],
                    "departments_invoked": data.get("departments_invoked", []),
                }
            )
        return tasks

    def departments(self) -> list[dict]:
        return [
            {
                "key": spec.key,
                "name_ar": spec.name_ar,
                "name_en": spec.name_en,
                "mandate": spec.mandate,
                "manager": spec.manager.get("title"),
                "agents": [a["id"] for a in spec.agents],
            }
            for spec in self.registry.all()
        ]
