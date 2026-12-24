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

    def _pass(self, task: DepartmentTask, plan: dict, feedback: dict | None = None) -> DepartmentResult:
        ctx = AgentContext(
            task_id=task.task_id,
            request=task.request,
            workspace=task.workspace,
            language=plan["language"],
            params={**task.params},
            feedback=feedback or {},
        )
        notes: list[str] = []
        errors: list[str] = []
        agents_used: list[str] = []

        self._log("agent_start", task_id=task.task_id, agent=self.coder.agent_id)
        author = self.coder.run(ctx)
        self._log("agent_end", "ok" if author.ok else "failed", task_id=task.task_id,
                  agent=author.agent_id, detail=author.detail)
        agents_used.append(author.agent_id)
        if not author.ok:
            errors.append(author.detail)
            return DepartmentResult("programming", False, files=author.files,
                                    notes=notes, errors=errors, agents_used=agents_used)
        path = author.data["path"]
        notes.append(f"الكود كتبه {author.agent_id}: {path}")

        ctx.params.update({"author": author.agent_id, "path": path})
        self._log("agent_start", task_id=task.task_id, agent=self.reviewer.agent_id)
        review = self.reviewer.run(ctx)
        self._log("agent_end", "ok" if review.ok else "failed", task_id=task.task_id,
                  agent=review.agent_id, detail=review.detail)
        agents_used.append(review.agent_id)
        notes.append(review.detail)

        self._log("agent_start", task_id=task.task_id, agent=self.tester.agent_id)
        test = self.tester.run(ctx)
        self._log("agent_end", "ok" if test.ok else "failed", task_id=task.task_id,
                  agent=test.agent_id, detail=test.detail)
        agents_used.append(test.agent_id)
        notes.append(test.detail)

        ok = bool(review.ok and test.ok)
        if not review.ok:
            errors.append("المراجعة: " + review.detail)
        if not test.ok:
            errors.append("الاختبار: " + test.detail)
        return DepartmentResult(
            "programming",
            ok,
            files=author.files,
            review=review.data,
            tests=test.data,
            notes=notes,
            errors=errors,
            agents_used=agents_used,
        )

    def execute(self, task: DepartmentTask) -> DepartmentResult:
        return self._pass(task, self.plan(task))

    def repair(self, task: DepartmentTask, feedback: dict) -> DepartmentResult:
        # الإصلاح يبدأ من جديد بنفس الوكلاء، مع تسجيل سبب الإعادة.
        # الخطأ المحقون يمثل عيباً في المحاولة الأولى فقط، فيُزال في الإصلاح،
        # إلا إذا كان الحقن دائماً (always_wrong) فتبقى المهمة فاشلة حتى نهاية المحاولات.
        if task.params.get("inject") != "always_wrong":
            task.params["inject"] = "none"
        result = self._pass(task, self.plan(task), feedback=feedback)
        result.notes.insert(0, "إصلاح بعد إعادة المهمة من المشرف: " + feedback.get("reason", ""))
        return result
