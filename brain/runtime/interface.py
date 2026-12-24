"""واجهة موحدة لكل الأقسام. كل قسم ينفذ نفس العقد، والفرق في التنفيذ لا في الشكل."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from .workspace import TaskWorkspace


@dataclass
class DepartmentTask:
    task_id: str
    request: str
    project: str
    workspace: TaskWorkspace
    params: dict[str, Any] = field(default_factory=dict)


@dataclass
class DepartmentResult:
    department: str
    ok: bool
    attempts: int = 0
    files: list[dict] = field(default_factory=list)
    review: dict = field(default_factory=dict)
    tests: dict = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    agents_used: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "department": self.department,
            "ok": self.ok,
            "attempts": self.attempts,
            "files": self.files,
            "review": self.review,
            "tests": self.tests,
            "notes": self.notes,
            "errors": self.errors,
            "agents_used": self.agents_used,
        }


class DepartmentInterface(ABC):
    """العقد الموحد: أي قسم ينفذ هذه الدوال الأربع."""

    key: str = ""
    name_ar: str = ""
    executable: bool = False

    @abstractmethod
    def plan(self, task: DepartmentTask) -> dict:
        """قرار المدير: ماذا سيُنفذ، وبأي وكلاء."""

    @abstractmethod
    def execute(self, task: DepartmentTask) -> DepartmentResult:
        """محاولة تنفيذ كاملة: كتابة، مراجعة، اختبار."""

    @abstractmethod
    def repair(self, task: DepartmentTask, feedback: dict) -> DepartmentResult:
        """إعادة المهمة للقسم بعد فشل: إصلاح محدد ثم محاولة جديدة."""

    def handoff_payload(self, result: DepartmentResult) -> dict:
        return {
            "department": self.key,
            "name_ar": self.name_ar,
            "result": result.to_dict(),
        }


class GenericDepartment(DepartmentInterface):
    """قسم كامل: يقدّم وكيلاً لكل خطوة، والمحرك يدير الدورة."""

    executable = True
    author = None
    reviewer = None
    verifier = None
    contract = None

    def __init__(self, audit=None):
        from .engine import ExecutionEngine

        self.engine = ExecutionEngine(audit)

    def build_context(self, task: "DepartmentTask", feedback: dict | None = None):
        raise NotImplementedError

    def execute(self, task: "DepartmentTask") -> DepartmentResult:
        return self.engine.run(self, task)

    def repair(self, task: "DepartmentTask", feedback: dict) -> DepartmentResult:
        return self.engine.run(self, task, feedback=feedback)

    def record_memory(self, task: "DepartmentTask", result: DepartmentResult) -> None:
        from .memory import open_memory

        memory = open_memory(task.workspace.root.parent.parent, self.key, self.key)
        memory.add("decision" if result.ok else "problem",
                   f"{self.key}: {'نجح' if result.ok else 'فشل'} تنفيذ الطلب",
                   task_id=task.task_id,
                   refs={"errors": result.errors[:3], "agents": result.agents_used})


class InterfaceOnlyDepartment(DepartmentInterface):
    """قسم لم يُبنِ تنفيذه بعد: الواجهة موجودة، والتنفيذ يرفض بوضوح."""

    executable = False

    def __init__(self, key: str, name_ar: str):
        self.key = key
        self.name_ar = name_ar

    def plan(self, task: DepartmentTask) -> dict:
        return {"department": self.key, "planned": False, "reason": "التنفيذ غير مبني في هذه المرحلة"}

    def execute(self, task: DepartmentTask) -> DepartmentResult:
        raise NotImplementedError(
            f"{self.key}: الواجهة الموحدة موجودة، لكن تنفيذ هذا القسم لم يُبنَ بعد"
        )

    def repair(self, task: DepartmentTask, feedback: dict) -> DepartmentResult:
        raise NotImplementedError(f"{self.key}: لا يوجد تنفيذ يمكن إصلاحه")
