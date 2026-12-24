"""مدير قسم البرمجة: يخطط، يوزّع الوكلاء، ويقرر الإصلاح."""
from __future__ import annotations

from .agents import AgentContext, ProgrammerAgent, ReviewerAgent, TesterAgent
from .interface import DepartmentResult, DepartmentTask


class ProgrammingManager:
    manager_id = "prog.manager"

    def __init__(self, audit=None):
        self.audit = audit
        self.coder = ProgrammerAgent()
        self.reviewer = ReviewerAgent()
        self.tester = TesterAgent()

    def plan(self, task: DepartmentTask) -> dict:
        language = self.coder._language(task.request, task.params)
        return {
            "manager": self.manager_id,
            "department": "programming",
            "language": language,
            "agents": [self.coder.agent_id, self.reviewer.agent_id, self.tester.agent_id],
            "order": ["write", "review", "test"],
            "rule": "الكاتب لا يراجع كوده، ولا نجاح بلا اختبار حقيقي",
            "inject": task.params.get("inject", "none"),
        }

    def _log(self, action: str, outcome: str = "ok", **detail) -> None:
        if self.audit is not None:
            self.audit.write(self.manager_id, action, outcome, **detail)

    def execute(self, task: DepartmentTask) -> DepartmentResult:  # pragma: no cover
        raise RuntimeError("الدورة انتقلت إلى محرك التنفيذ الموحد: brain/runtime/engine.py")

    def repair(self, task: DepartmentTask, feedback: dict) -> DepartmentResult:  # pragma: no cover
        raise RuntimeError("الدورة انتقلت إلى محرك التنفيذ الموحد: brain/runtime/engine.py")
