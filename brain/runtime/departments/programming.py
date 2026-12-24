"""قسم البرمجة: ينفذ الواجهة الموحدة فعلياً."""
from __future__ import annotations

from ..interface import DepartmentInterface, DepartmentResult, DepartmentTask
from ..manager import ProgrammingManager


class ProgrammingDepartment(DepartmentInterface):
    key = "programming"
    name_ar = "قسم البرمجة"
    executable = True

    def __init__(self):
        self.manager = ProgrammingManager()

    def plan(self, task: DepartmentTask) -> dict:
        return self.manager.plan(task)

    def execute(self, task: DepartmentTask) -> DepartmentResult:
        return self.manager.execute(task)

    def repair(self, task: DepartmentTask, feedback: dict) -> DepartmentResult:
        return self.manager.repair(task, feedback)
