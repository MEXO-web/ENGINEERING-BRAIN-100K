"""قسم البحث والتطوير: تقرير بمنهج ومصادر وحدود، ورفض بدل اختلاق مصدر."""
from __future__ import annotations

from ..agents import AgentContext
from ..agents.research_reviewer import ResearchReviewerAgent
from ..agents.research_verifier import ResearchVerifierAgent
from ..agents.researcher import ResearcherAgent
from ..contract import DepartmentContract
from ..interface import DepartmentTask, GenericDepartment


class ResearchDepartment(GenericDepartment):
    key = "research_development"
    name_ar = "قسم البحث والتطوير"
    contract = DepartmentContract(
        key="research_development",
        name_ar="قسم البحث والتطوير",
        responsibilities=("استكشاف تقنية أو حل", "جمع أدلة من مصادر", "تسجيل النتائج وحدودها"),
        task_types=("بحث عن تقنية", "مقارنة بدائل", "تجربة أولية موثقة"),
        permitted_agents=("rnd.scout", "rnd.reviewer", "rnd.verifier"),
        inputs=("نص الطلب", "سجل المصادر المعتمد"),
        outputs=("docs/research_report.md", "artifacts/review.json", "artifacts/verification.json"),
        tools=("سجل المصادر", "التحقق من الوصول للمصدر", "مطابقة الاقتباس بالصفحة"),
        quality_standards=("كل نتيجة لها مصدر أو موسومة كاستنتاج", "منهج من ثلاث خطوات على الأقل",
                           "حدود الاستنتاجات مكتوبة", "الثقة معلنة"),
        success_conditions=("المصادر المذكورة موجودة وتُفتح الآن", "أو إعلان صريح بغياب المصدر مع ثقة منخفضة"),
        failure_conditions=("مصدر غير موجود في السجل", "اقتباس غير مطابق للصفحة", "نتيجة بلا مصدر وغير موسومة"),
        memory_scope="departments/research_development/",
        consult_allowed=("artificial_intelligence", "database_engineering", "performance_engineering"),
    )

    def __init__(self, audit=None):
        super().__init__(audit)
        self.author = ResearcherAgent()
        self.reviewer = ResearchReviewerAgent()
        self.verifier = ResearchVerifierAgent()

    def plan(self, task: DepartmentTask) -> dict:
        return {
            "manager": "rnd.manager",
            "department": self.key,
            "agents": [self.author.agent_id, self.reviewer.agent_id, self.verifier.agent_id],
            "order": ["research", "review", "verify_sources"],
            "rule": "لا مصدر مختلق: إما مصدر يُفتح ويُطابق، أو إعلان صريح وثقة منخفضة",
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
