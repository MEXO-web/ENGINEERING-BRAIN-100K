"""قسم معمارية البرمجيات: خطة مكتوبة، مراجعة مستقلة، وتحقق آلي."""
from __future__ import annotations

from ..agents import AgentContext
from ..agents.arch_reviewer import ArchReviewerAgent
from ..agents.arch_verifier import ArchVerifierAgent
from ..agents.architect import ArchitectAgent
from ..contract import DepartmentContract
from ..interface import DepartmentTask, GenericDepartment


class ArchitectureDepartment(GenericDepartment):
    key = "software_architecture"
    name_ar = "قسم معمارية البرمجيات"
    contract = DepartmentContract(
        key="software_architecture",
        name_ar="قسم معمارية البرمجيات",
        responsibilities=("تحديد حدود الوحدات", "اتجاه الاعتماديات", "قرار معماري مكتوب ومبرر"),
        task_types=("تصميم هيكل نظام", "مراجعة حدود وحدات", "قرار بين بدائل معمارية"),
        permitted_agents=("arch.designer", "arch.reviewer", "arch.verifier"),
        inputs=("نص الطلب", "القيود المعروفة", "البدائل المتاحة"),
        outputs=("docs/architecture_plan.md", "artifacts/review.json", "artifacts/verification.json"),
        tools=("تحليل بنية الخطة", "فحص الأقسام والبدائل"),
        quality_standards=("خيارَان على الأقل بمزايا وعيوب", "قرار يسمّي خياراً",
                           "مقايضات ومخاطر وحدود مكتوبة", "مراجعة مستقلة عن الكاتب"),
        success_conditions=("المراجعة قبلت", "كل فحوص البنية نجحت"),
        failure_conditions=("قسم ناقص", "أقل من خيارين", "قرار بلا خيار", "مراجعة رفضت"),
        memory_scope="departments/software_architecture/",
        consult_allowed=("cybersecurity", "performance_engineering", "database_engineering"),
        consult_forbidden=("research_development",),
    )

    def __init__(self, audit=None):
        super().__init__(audit)
        self.author = ArchitectAgent()
        self.reviewer = ArchReviewerAgent()
        self.verifier = ArchVerifierAgent()

    def plan(self, task: DepartmentTask) -> dict:
        return {
            "manager": "arch.manager",
            "department": self.key,
            "agents": [self.author.agent_id, self.reviewer.agent_id, self.verifier.agent_id],
            "order": ["design", "review", "verify"],
            "rule": "لا خطة بلا بدائل ومقايضات، ولا قبول بلا مراجعة مستقلة وفحص آلي",
        }

    def build_context(self, task: DepartmentTask, feedback: dict | None = None) -> AgentContext:
        return AgentContext(
            task_id=task.task_id,
            request=task.request,
            workspace=task.workspace,
            language="ar",
            params={**task.params},
            feedback=feedback or {},
        )
