"""مشرف التنفيذ: يدير دورة حياة المهمة ويسجل كل خطوة ويقرر الإعادة والتسليم."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from ..audit import AuditLog
from ..config import AUDIT_FILE, PROJECTS_DIR
from ..departments import DepartmentRegistry
from .consultation import ConsultationBroker, ConsultationDenied
from .departments import ArchitectureDepartment, ProgrammingDepartment, ResearchDepartment
from .handoff import build_handoff
from .interface import DepartmentResult, DepartmentTask, InterfaceOnlyDepartment
from .states import ARABIC, TaskState, transition
from .workspace import TaskWorkspace

MAX_ATTEMPTS = 3


class DepartmentRuntime:
    def __init__(self, root: Path | None = None, max_attempts: int = MAX_ATTEMPTS):
        self.root = Path(root) if root else None
        self.projects_dir = (self.root / "projects") if self.root else PROJECTS_DIR
        self.projects_dir.mkdir(parents=True, exist_ok=True)
        audit_path = (self.root / "logs" / "audit.jsonl") if self.root else AUDIT_FILE
        self.audit = AuditLog(audit_path)
        self.max_attempts = max_attempts
        self.registry = DepartmentRegistry()
        self.departments = {
            "programming": ProgrammingDepartment(self.audit),
            "software_architecture": ArchitectureDepartment(self.audit),
            "research_development": ResearchDepartment(self.audit),
        }
        for spec in self.registry.all():
            if spec.key not in self.departments:
                self.departments[spec.key] = InterfaceOnlyDepartment(spec.key, spec.name_ar)
        for department in self.departments.values():
            if hasattr(department, "manager"):
                department.manager.audit = self.audit

    # ---------- helpers ----------

    def project_dir(self, project: str) -> Path:
        safe = "".join(ch for ch in project if ch.isalnum() or ch in "-_") or "default"
        path = self.projects_dir / safe
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _save(self, record: dict, project: str) -> None:
        path = self.project_dir(project) / f"{record['task_id']}.json"
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        record["task_file"] = str(path)

    def _state(self, record: dict, new_state: TaskState, note: str) -> None:
        transition(record, new_state, note)
        self.audit.write("runtime", "task_state", "ok", task_id=record["task_id"],
                         state=record["state"], note=note)

    # ---------- lifecycle ----------

    def run(self, record: dict, params: dict | None = None) -> dict:
        params = dict(params or {})
        department_key = record["route"]["primary"]
        department = self.departments[department_key]
        record.setdefault("state", TaskState.ROUTED.value)
        record["execution"] = {
            "department": department_key,
            "executable": department.executable,
            "attempts": 0,
            "runs": [],
        }
        self.audit.write("runtime", "execution_start", "ok", task_id=record["task_id"],
                         department=department_key, executable=department.executable)

        if not department.executable:
            record["execution"]["note"] = "القسم غير قابل للتنفيذ في هذه المرحلة: الواجهة موجودة فقط"
            self.audit.write("runtime", "department_not_executable", "skipped",
                             task_id=record["task_id"], department=department_key)
            self._save(record, record["project"])
            return record

        workspace = TaskWorkspace(self.project_dir(record["project"]), record["task_id"])
        task = DepartmentTask(
            task_id=record["task_id"],
            request=record["request"],
            project=record["project"],
            workspace=workspace,
            params=params,
        )
        plan = department.plan(task)
        self.audit.write("prog.manager", "plan", "ok", task_id=record["task_id"], **plan)

        self._state(record, TaskState.IN_PROGRESS, f"بدء التنفيذ في {department_key}")
        result: DepartmentResult | None = None
        attempts = 0
        while attempts < self.max_attempts:
            attempts += 1
            self.audit.write("runtime", "attempt_start", "ok", task_id=record["task_id"],
                             attempt=attempts)
            result = department.execute(task) if attempts == 1 else department.repair(
                task, {"reason": "; ".join((result.errors if result else [])), "attempt": attempts}
            )
            result.attempts = attempts
            record["execution"]["attempts"] = attempts
            record["execution"]["runs"].append(result.to_dict())
            self.audit.write(
                "runtime", "attempt_result", "ok" if result.ok else "failed",
                task_id=record["task_id"], attempt=attempts,
                review=(result.review or {}).get("verdict"),
                tests=(result.tests or {}).get("verdict"),
                errors=result.errors,
            )
            if result.ok:
                self._state(record, TaskState.SUCCEEDED, f"نجحت المحاولة {attempts}")
                break
            self._state(record, TaskState.FAILED, "فشل الاختبار أو المراجعة: " + "; ".join(result.errors))
            if attempts >= self.max_attempts:
                self.audit.write("runtime", "execution_failed", "failed",
                                 task_id=record["task_id"], attempts=attempts)
                break
            self._state(record, TaskState.IN_PROGRESS, "إعادة المهمة إلى القسم للإصلاح")

        if result is not None and result.ok:
            self._state(record, TaskState.READY_FOR_HANDOFF, "حزمة التسليم جاهزة")
            record["handoff"] = build_handoff(record, result, workspace)
            self.audit.write("runtime", "handoff_ready", "ok", task_id=record["task_id"],
                             files=len(record["handoff"]["files"]))
        record["execution"]["final_state_ar"] = ARABIC[TaskState(record["state"])]
        self._save(record, record["project"])
        return record

    # ---------- contracts and consultations ----------

    def contracts(self) -> dict:
        """عقد لكل الأقسام الاثني عشر: الثلاثة المنفذة بعقودها، والباقي من مواصفاتها."""
        from .contract import contract_from_spec

        published = {}
        for spec in self.registry.all():
            department = self.departments[spec.key]
            contract = getattr(department, "contract", None)
            published[spec.key] = contract or contract_from_spec(spec, department.executable)
        return published

    def contract(self, key: str) -> dict:
        contract = self.contracts().get(key)
        if contract is None:
            raise KeyError(f"لا يوجد عقد منشور للقسم: {key}")
        return contract.to_dict()

    def consult(self, from_key: str, to_key: str, question: str, task_id: str = "") -> dict:
        broker = ConsultationBroker(self.contracts(), self.audit, self.projects_dir)
        return broker.consult(from_key, to_key, question, task_id=task_id)

    # ---------- reads ----------

    def load(self, task_id: str, project: str = "default") -> dict:
        path = self.project_dir(project) / f"{task_id}.json"
        if not path.exists():
            raise FileNotFoundError(f"no such task: {task_id}")
        return json.loads(path.read_text(encoding="utf-8"))

    def handoff(self, task_id: str, project: str = "default") -> dict:
        path = self.project_dir(project) / "tasks" / task_id / "artifacts" / "handoff.json"
        if not path.exists():
            raise FileNotFoundError(f"no handoff package for {task_id}")
        return json.loads(path.read_text(encoding="utf-8"))
