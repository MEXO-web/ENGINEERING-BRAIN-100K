"""محرك التنفيذ الموحد: دورة واحدة تخدم كل الأقسام (كتابة، مراجعة، تحقق)."""
from __future__ import annotations

from .interface import DepartmentResult, DepartmentTask


class ExecutionEngine:
    """الدورة المستخرجة من قسم البرمجة: تصلح لأي قسم يقدم وكيلاً لكل خطوة."""

    def __init__(self, audit=None):
        self.audit = audit

    def _log(self, action: str, outcome: str, **detail) -> None:
        if self.audit is not None:
            self.audit.write(detail.pop("actor", "engine"), action, outcome, **detail)

    def run(self, department, task: DepartmentTask, feedback: dict | None = None) -> DepartmentResult:
        ctx = department.build_context(task, feedback)
        notes: list[str] = []
        errors: list[str] = []
        agents_used: list[str] = []

        def step(agent, label: str):
            self._log("agent_start", "ok", task_id=task.task_id, agent=agent.agent_id, step=label)
            outcome = agent.run(ctx)
            self._log("agent_end", "ok" if outcome.ok else "failed", task_id=task.task_id,
                      agent=outcome.agent_id, detail=outcome.detail)
            agents_used.append(outcome.agent_id)
            notes.append(outcome.detail)
            return outcome

        produced = step(department.author, "produce")
        if not produced.ok:
            errors.append(produced.detail)
            result = DepartmentResult(department.key, False, files=produced.files, notes=notes,
                                      errors=errors, agents_used=agents_used)
            department.record_memory(task, result)
            return result

        ctx.params.update({"author": produced.agent_id, **produced.data})
        review = step(department.reviewer, "review")
        verification = step(department.verifier, "verify")

        if not review.ok:
            errors.append("المراجعة: " + review.detail)
        if not verification.ok:
            errors.append("التحقق: " + verification.detail)
        result = DepartmentResult(
            department.key,
            bool(review.ok and verification.ok),
            files=produced.files,
            review=review.data,
            tests=verification.data,
            notes=notes,
            errors=errors,
            agents_used=agents_used,
        )
        department.record_memory(task, result)
        return result
