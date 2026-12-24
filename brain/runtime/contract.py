"""العقد الموحد لكل قسم: ما يفعله، ما يقبله، من يعمل فيه، وما يعني النجاح والفشل."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class DepartmentContract:
    key: str
    name_ar: str
    responsibilities: tuple[str, ...]
    task_types: tuple[str, ...]
    permitted_agents: tuple[str, ...]
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    tools: tuple[str, ...]
    quality_standards: tuple[str, ...]
    success_conditions: tuple[str, ...]
    failure_conditions: tuple[str, ...]
    memory_scope: str
    consult_allowed: tuple[str, ...] = ()
    consult_forbidden: tuple[str, ...] = ()

    REQUIRED = (
        "responsibilities", "task_types", "permitted_agents", "inputs", "outputs",
        "tools", "quality_standards", "success_conditions", "failure_conditions",
    )

    def problems(self) -> list[str]:
        issues = []
        for name in self.REQUIRED:
            value = getattr(self, name)
            if not value:
                issues.append(f"{self.key}: الحقل {name} فارغ")
        if not self.memory_scope.startswith("departments/"):
            issues.append(f"{self.key}: نطاق الذاكرة يجب أن يكون داخل departments/")
        if self.key in self.consult_allowed:
            issues.append(f"{self.key}: القسم لا يستشير نفسه")
        return issues

    def may_consult(self, other: str) -> bool:
        if other in self.consult_forbidden:
            return False
        return other in self.consult_allowed

    def to_dict(self) -> dict:
        data = asdict(self)
        for key, value in list(data.items()):
            if isinstance(value, tuple):
                data[key] = list(value)
        return data


CONSULT_DEFAULTS = {
    "cybersecurity": ("database_engineering", "networking", "performance_engineering"),
    "performance_engineering": ("database_engineering", "cybersecurity"),
    "research_development": ("artificial_intelligence", "database_engineering", "performance_engineering"),
}


def contract_from_spec(spec, executable: bool) -> DepartmentContract:
    """عقد موحد لكل قسم من مواصفته المحفوظة، حتى الأقسام التي لم يُبنَ تنفيذها بعد."""
    gates = spec.quality_standard.get("required_gates", [])
    standards = tuple([f"بوابة مطلوبة: {gate}" for gate in gates] or ["معيار الجودة المعلن في مواصفة القسم"])
    return DepartmentContract(
        key=spec.key,
        name_ar=spec.name_ar,
        responsibilities=(spec.mandate,),
        task_types=tuple(list(spec.keywords)[:3]) or (spec.name_ar,),
        permitted_agents=tuple(agent["id"] for agent in spec.agents),
        inputs=("نص الطلب", "قرار التوجيه"),
        outputs=(("مخرجات تنفيذية داخل مساحة المهمة",) if executable
                 else ("لا مخرجات تنفيذية بعد: الواجهة فقط",)),
        tools=tuple(spec.tools_policy.get("allowed", [])),
        quality_standards=standards,
        success_conditions=(("اجتياز بوابات الجودة المعلنة",) if executable
                            else ("لا يُعلن نجاح قبل بناء التنفيذ واختباره",)),
        failure_conditions=(("أي بوابة جودة تفشل",) if executable
                            else ("طلب تنفيذ قبل بناء القسم",)),
        memory_scope=f"departments/{spec.key}/",
        consult_allowed=CONSULT_DEFAULTS.get(spec.key, ("cybersecurity", "performance_engineering")),
    )
