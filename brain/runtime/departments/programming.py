"""قسم البرمجة: يعمل عبر محرك التنفيذ الموحد."""
from __future__ import annotations

from ..agents import AgentContext
from ..contract import DepartmentContract
from ..interface import DepartmentTask, GenericDepartment
from ..manager import ProgrammingManager


class ProgrammingDepartment(GenericDepartment):
    key = "programming"
    name_ar = "قسم البرمجة"
    contract = DepartmentContract(
        key="programming",
        name_ar="قسم البرمجة",
        responsibilities=("كتابة كود التشغيل", "كتابة اختبار الوحدة", "إصلاح عيوب التنفيذ"),
        task_types=("كود جديد", "تعديل دالة", "إصلاح خطأ تنفيذي"),
        permitted_agents=("prog.coder", "prog.reviewer", "prog.tester"),
        inputs=("نص الطلب", "لغة التنفيذ", "عقد البرنامج المطلوب"),
        outputs=("src/main.cpp أو src/main.py", "تقرير اختبار", "تقرير مراجعة", "حزمة تسليم"),
        tools=("g++", "python3", "unittest"),
        quality_standards=("مراجعة مستقلة عن الكاتب", "بناء حقيقي", "تشغيل حقيقي ومقارنة الناتج"),
        success_conditions=("المراجعة قبلت", "البناء نجح", "الناتج يساوي المتوقع"),
        failure_conditions=("المراجعة رفضت", "البناء فشل", "الناتج مختلف عن المتوقع"),
        memory_scope="departments/programming/",
        consult_allowed=("performance_engineering", "cybersecurity"),
    )

    def __init__(self, audit=None):
        super().__init__(audit)
        self.manager = ProgrammingManager(audit)
        self.author = self.manager.coder
        self.reviewer = self.manager.reviewer
        self.verifier = self.manager.tester

    def plan(self, task: DepartmentTask) -> dict:
        return self.manager.plan(task)

    def build_context(self, task: DepartmentTask, feedback: dict | None = None) -> AgentContext:
        plan = self.plan(task)
        return AgentContext(
            task_id=task.task_id,
            request=task.request,
            workspace=task.workspace,
            language=plan["language"],
            params={**task.params},
            feedback=feedback or {},
        )

    def repair(self, task: DepartmentTask, feedback: dict):
        if task.params.get("inject") != "always_wrong":
            task.params["inject"] = "none"
        return self.engine.run(self, task, feedback=feedback)
