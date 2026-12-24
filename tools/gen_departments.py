"""Writes the twelve department specifications as JSON files.

The specifications are data, not code: the central brain reads them at runtime.
Run: python3 tools/gen_departments.py
"""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "brain" / "departments"

DEPARTMENTS = [
    {
        "key": "programming",
        "name_ar": "قسم البرمجة",
        "name_en": "Programming Department",
        "mandate": "كتابة وتعديل كود التشغيل: الدوال، الوحدات، المكتبات، وإصلاح عيوب التنفيذ.",
        "concrete_worker": True,
        "manager": {
            "title": "مدير قسم البرمجة",
            "decides": ["تصميم الوحدة", "تقسيم الدالة إلى وحدات", "أسلوب التنفيذ", "الحاجة لاستشارة"],
            "escalates_to": "brain.central",
        },
        "agents": [
            {"id": "prog.implementer", "role": "كتابة الكود", "permissions": ["write_project", "read_project"]},
            {"id": "prog.tester", "role": "كتابة اختبارات الوحدة للوحدة الجديدة", "permissions": ["write_project", "run_tests"]},
        ],
        "tools_policy": {"allowed": ["read_file", "write_project", "run_isolated_tests"], "forbidden": ["network", "write_protected", "publish"]},
        "quality_standard": {"required_gates": ["code_review", "unit_tests", "security"], "min_tests": 1, "max_line_length": 120},
        "keywords": {
            "كود": 3, "برمجة": 3, "دالة": 3, "دوال": 3, "وحدة": 2, "ملف": 1.5, "مكتبة": 2,
            "اكتب": 1.5, "نفذ": 1.5, "صلح": 1.5, "code": 3, "function": 3, "module": 2,
            "implement": 3, "refactor": 3, "script": 2, "python": 2.5, "javascript": 2.5,
        },
        "consult_triggers": [
            {"term": "أداء", "consult": "performance", "why": "الكود الجديد قد يغيّر زمن التنفيذ"},
            {"term": "performance", "consult": "performance", "why": "الكود الجديد قد يغيّر زمن التنفيذ"},
        ],
    },
    {
        "key": "software_architecture",
        "name_ar": "قسم معمارية البرمجيات",
        "name_en": "Software Architecture Department",
        "mandate": "تصميم هيكل النظام: الحدود بين الوحدات، الاعتماديات، الطبقات، والقرارات المعمارية.",
        "concrete_worker": False,
        "manager": {
            "title": "مدير قسم المعمارية",
            "decides": ["حدود الوحدات", "اتجاه الاعتماديات", "نمط التقسيم", "ما يُرفض معمارياً"],
            "escalates_to": "brain.central",
        },
        "agents": [
            {"id": "arch.designer", "role": "تصميم الهيكل والقرارات", "permissions": ["read_project", "write_docs"]},
            {"id": "arch.reviewer", "role": "مراجعة الالتزام بالحدود", "permissions": ["read_project", "review"]},
        ],
        "tools_policy": {"allowed": ["read_file", "write_docs"], "forbidden": ["write_project", "network", "publish"]},
        "quality_standard": {"required_gates": ["docs_evidence", "code_review"], "must_state_tradeoffs": True},
        "keywords": {
            "معمارية": 3.5, "هيكل": 2.5, "تصميم النظام": 3.5, "طبقات": 2.5, "اعتمادية": 2.5,
            "وحدات مستقلة": 3, "وحدات": 2, "اعتمادي": 2.5, "حدود الوحدات": 3,
            "منظومة": 2, "architecture": 3.5, "layers": 2.5,
            "dependencies": 2.5, "design system": 3, "monolith": 2.5, "microservice": 2.5,
        },
        "consult_triggers": [
            {"term": "أمان", "consult": "cybersecurity", "why": "الحدود بين الوحدات تحدد سطح الهجوم"},
            {"term": "security", "consult": "cybersecurity", "why": "الحدود بين الوحدات تحدد سطح الهجوم"},
        ],
    },
    {
        "key": "research_development",
        "name_ar": "قسم البحث والتطوير",
        "name_en": "Research & Development Department",
        "mandate": "استكشاف تقنية أو حل غير مثبت، جمع الأدلة، وتجربة أولية موثقة بنتيجتها.",
        "concrete_worker": False,
        "manager": {
            "title": "مدير قسم البحث والتطوير",
            "decides": ["ما يستحق التجربة", "مصادر الأدلة", "حدود التجربة", "متى نتوقف"],
            "escalates_to": "brain.central",
        },
        "agents": [
            {"id": "rnd.scout", "role": "جمع المصادر والأدلة", "permissions": ["read_all", "kb_read"]},
            {"id": "rnd.experimenter", "role": "تجربة أولية وتسجيل النتيجة", "permissions": ["write_project", "run_isolated_tests"]},
        ],
        "tools_policy": {"allowed": ["read_file", "write_project", "run_isolated_tests", "kb_read"], "forbidden": ["publish", "network"]},
        "quality_standard": {"required_gates": ["docs_evidence"], "must_record_experiment_result": True},
        "keywords": {
            "بحث": 3, "استكشاف": 3, "تجربة": 2.5, "تقنية جديدة": 3, "مقارنة": 2,
            "research": 3, "prototype": 3, "feasibility": 3, "compare": 2, "benchmark study": 2.5,
        },
        "consult_triggers": [],
    },
    {
        "key": "error_analysis",
        "name_ar": "قسم تحليل الأخطاء",
        "name_en": "Error Analysis Department",
        "mandate": "تحديد السبب الجذري لخطأ واقع وربطه بدليل، لا تخميناً.",
        "concrete_worker": False,
        "manager": {
            "title": "مدير قسم تحليل الأخطاء",
            "decides": ["السبب الجذري", "الدليل الكافي", "هل العيب في الكود أم في القياس"],
            "escalates_to": "brain.central",
        },
        "agents": [
            {"id": "err.triager", "role": "تصنيف الخطأ وجمع الأثر", "permissions": ["read_all", "kb_read"]},
            {"id": "err.rootcause", "role": "تحديد السبب الجذري", "permissions": ["read_all", "kb_write"]},
        ],
        "tools_policy": {"allowed": ["read_file", "run_isolated_tests", "kb_read", "kb_write"], "forbidden": ["write_protected", "publish"]},
        "quality_standard": {"required_gates": ["docs_evidence"], "must_name_root_cause": True},
        "keywords": {
            "خطأ": 3, "أخطاء": 3, "باج": 3, "كراش": 3, "توقف": 2.5, "سبب جذري": 3.5,
            "بيحصل": 1.5, "مش شغال": 2.5, "مش بيشتغل": 2.5, "بيفشل": 2.5, "bug": 3,
            "crash": 3, "error": 3, "root cause": 3.5, "debug": 3, "traceback": 3, "regression": 2.5,
        },
        "consult_triggers": [
            {"term": "اختبار", "consult": "testing_qa", "why": "قد يكون العيب في الاختبار نفسه"},
            {"term": "test", "consult": "testing_qa", "why": "قد يكون العيب في الاختبار نفسه"},
        ],
    },
    {
        "key": "game_development",
        "name_ar": "قسم تطوير الألعاب",
        "name_en": "Game Development Department",
        "mandate": "بناء أنظمة اللعب: الحركة، الفيزياء، المشاهد، والتحكم.",
        "concrete_worker": False,
        "manager": {
            "title": "مدير قسم الألعاب",
            "decides": ["حلقة اللعب", "نموذج الفيزياء", "حدود المحرك", "ما يُختبر على الجهاز"],
            "escalates_to": "brain.central",
        },
        "agents": [
            {"id": "game.gameplay", "role": "أنظمة اللعب", "permissions": ["write_project", "run_isolated_tests"]},
            {"id": "game.render", "role": "المشهد والرندر", "permissions": ["write_project"]},
        ],
        "tools_policy": {"allowed": ["read_file", "write_project", "run_isolated_tests"], "forbidden": ["network", "publish"]},
        "quality_standard": {"required_gates": ["code_review", "unit_tests"], "measure_on_target_device": True},
        "keywords": {
            "لعبة": 3.5, "ألعاب": 3, "محرك": 3, "فيزياء": 3, "حركة": 2, "مشهد": 2,
            "كاميرا": 2, "رندر": 2.5, "game": 3.5, "gameplay": 3, "physics": 3, "scene": 2, "camera": 2,
        },
        "consult_triggers": [
            {"term": "أداء", "consult": "performance", "why": "اللعب يحتاج قياس إطارات حقيقي"},
        ],
    },
    {
        "key": "artificial_intelligence",
        "name_ar": "قسم الذكاء الاصطناعي",
        "name_en": "Artificial Intelligence Department",
        "mandate": "بناء وتقييم أنظمة التعلم والاستدلال: البيانات، النموذج، والقياس.",
        "concrete_worker": False,
        "manager": {
            "title": "مدير قسم الذكاء الاصطناعي",
            "decides": ["نوع النموذج", "معيار التقييم", "حدود البيانات", "متى نقول إنه لم ينجح"],
            "escalates_to": "brain.central",
        },
        "agents": [
            {"id": "ai.modeler", "role": "بناء النموذج", "permissions": ["write_project", "run_isolated_tests"]},
            {"id": "ai.evaluator", "role": "قياس الجودة", "permissions": ["read_project", "run_isolated_tests", "review"]},
        ],
        "tools_policy": {"allowed": ["read_file", "write_project", "run_isolated_tests"], "forbidden": ["publish", "network"]},
        "quality_standard": {"required_gates": ["unit_tests", "docs_evidence"], "must_state_evaluation_metric": True},
        "keywords": {
            "ذكاء اصطناعي": 3.5, "نموذج": 2.5, "تدريب": 3, "شبكة عصبية": 3, "تعلم": 2.5,
            "استدلال": 2.5, "llm": 3, "model": 2.5, "training": 3, "inference": 2.5, "embedding": 3,
        },
        "consult_triggers": [
            {"term": "بيانات", "consult": "database_engineering", "why": "تدفق البيانات ومصدرها"},
        ],
    },
    {
        "key": "database_engineering",
        "name_ar": "قسم هندسة قواعد البيانات",
        "name_en": "Database Engineering Department",
        "mandate": "تصميم المخططات، الاستعلامات، الفهرسة، والترحيلات.",
        "concrete_worker": True,
        "manager": {
            "title": "مدير قسم قواعد البيانات",
            "decides": ["المخطط", "المفاتيح", "الفهارس", "طريقة الترحيل"],
            "escalates_to": "brain.central",
        },
        "agents": [
            {"id": "db.schema", "role": "تصميم المخطط", "permissions": ["write_project", "run_isolated_tests"]},
            {"id": "db.query", "role": "الاستعلامات والفهرسة", "permissions": ["write_project"]},
        ],
        "tools_policy": {"allowed": ["read_file", "write_project", "run_isolated_tests"], "forbidden": ["write_protected", "publish", "network"]},
        "quality_standard": {"required_gates": ["sql_executes", "docs_evidence"], "require_primary_keys": True},
        "keywords": {
            "قاعدة بيانات": 3.5, "قواعد بيانات": 3.5, "جدول": 2.5, "جداول": 2.5, "استعلام": 3,
            "فهرسة": 3, "مخطط": 2, "ترحيل": 2.5, "sql": 3, "database": 3.5, "query": 3,
            "index": 2.5, "schema": 2.5, "migration": 2.5, "table": 2.5,
        },
        "consult_triggers": [
            {"term": "أمان", "consult": "cybersecurity", "why": "المخطط والصلاحيات تحدد حماية البيانات"},
            {"term": "security", "consult": "cybersecurity", "why": "المخطط والصلاحيات تحدد حماية البيانات"},
            {"term": "أداء", "consult": "performance", "why": "الاستعلامات تحدد زمن الاستجابة"},
        ],
    },
    {
        "key": "networking",
        "name_ar": "قسم الشبكات",
        "name_en": "Networking Department",
        "mandate": "الاتصال بين الأنظمة: البروتوكولات، نقاط النهاية، والتوصيل.",
        "concrete_worker": False,
        "manager": {
            "title": "مدير قسم الشبكات",
            "decides": ["البروتوكول", "شكل الطلب والرد", "حدود إعادة المحاولة", "زمن المهلة"],
            "escalates_to": "brain.central",
        },
        "agents": [
            {"id": "net.protocol", "role": "تصميم الاتصال", "permissions": ["write_project", "write_docs"]},
            {"id": "net.checker", "role": "فحص التوصيل", "permissions": ["read_project", "run_isolated_tests"]},
        ],
        "tools_policy": {"allowed": ["read_file", "write_project", "run_isolated_tests"], "forbidden": ["network", "publish"]},
        "quality_standard": {"required_gates": ["docs_evidence", "unit_tests"], "state_timeouts": True},
        "keywords": {
            "شبكة": 3, "اتصال": 2.5, "بروتوكول": 3, "سوكيت": 3, "خادم": 2, "طلب": 1.5,
            "network": 3, "http": 3, "tcp": 3, "socket": 3, "endpoint": 3, "api": 2, "dns": 3,
        },
        "consult_triggers": [
            {"term": "أمان", "consult": "cybersecurity", "why": "كل اتصال خارجي سطح هجوم"},
        ],
    },
    {
        "key": "cybersecurity",
        "name_ar": "قسم الأمن السيبراني",
        "name_en": "Cybersecurity Department",
        "mandate": "حماية النظام: الثغرات، المصادقة، التشفير، وسطح الهجوم.",
        "concrete_worker": False,
        "manager": {
            "title": "مدير قسم الأمن",
            "decides": ["ما يُعد ثغرة", "ما يُحجب", "ما يُسجل", "ما يحتاج تدقيقاً خارجياً"],
            "escalates_to": "brain.central",
        },
        "agents": [
            {"id": "sec.auditor", "role": "تدقيق الكود والصلاحيات", "permissions": ["read_all", "review", "block"]},
            {"id": "sec.advisor", "role": "استشارات أمنية للأقسام", "permissions": ["read_all", "write_docs"]},
        ],
        "tools_policy": {"allowed": ["read_file", "review", "block", "write_docs"], "forbidden": ["network", "publish", "write_protected"]},
        "quality_standard": {"required_gates": ["security"], "block_on_finding": True},
        "keywords": {
            "أمان": 3.5, "امان": 3.5, "ثغرة": 3.5, "تشفير": 3, "اختراق": 3, "مصادقة": 3,
            "صلاحيات": 2.5, "security": 3.5, "vulnerability": 3.5, "encryption": 3,
            "authentication": 3, "injection": 3, "xss": 3, "exploit": 3,
        },
        "consult_triggers": [],
    },
    {
        "key": "performance_engineering",
        "name_ar": "قسم هندسة الأداء",
        "name_en": "Performance Engineering Department",
        "mandate": "قياس وتحسين الزمن والذاكرة، بقياس قبل وبعد لا بانطباع.",
        "concrete_worker": False,
        "manager": {
            "title": "مدير قسم الأداء",
            "decides": ["ما يُقاس", "الأداة", "حد القبول", "هل التحسين حقيقي"],
            "escalates_to": "brain.central",
        },
        "agents": [
            {"id": "perf.measure", "role": "القياس والتحليل", "permissions": ["read_project", "run_isolated_tests"]},
            {"id": "perf.optimize", "role": "التحسين", "permissions": ["write_project"]},
        ],
        "tools_policy": {"allowed": ["read_file", "write_project", "run_isolated_tests"], "forbidden": ["publish", "network"]},
        "quality_standard": {"required_gates": ["performance", "unit_tests"], "must_show_before_after": True},
        "keywords": {
            "أداء": 3.5, "اداء": 3.5, "بطء": 3.5, "بطيء": 3, "سرعة": 2.5, "تحسين": 2,
            "ذاكرة": 2.5, "استجابة": 2.5, "performance": 3.5, "latency": 3, "slow": 3,
            "optimize": 3, "profiling": 3, "memory": 2.5, "fps": 2.5,
        },
        "consult_triggers": [
            {"term": "قاعدة بيانات", "consult": "database_engineering", "why": "الاستعلام قد يكون هو العنق"},
        ],
    },
    {
        "key": "testing_qa",
        "name_ar": "قسم الاختبار والجودة",
        "name_en": "Testing & Quality Assurance Department",
        "mandate": "إثبات أن التغيير يعمل: اختبارات وحدة وتكامل، وتغطية، ومنع الاعتماد بلا دليل.",
        "concrete_worker": True,
        "manager": {
            "title": "مدير قسم الاختبار",
            "decides": ["ما يُختبر", "حد القبول", "إعادة المهمة لمن", "ما يُحجب"],
            "escalates_to": "brain.central",
        },
        "agents": [
            {"id": "qa.unittest", "role": "اختبارات الوحدة", "permissions": ["write_project", "run_tests", "review"]},
            {"id": "qa.integration", "role": "اختبارات التكامل", "permissions": ["write_project", "run_tests"]},
            {"id": "qa.gatekeeper", "role": "بوابة القبول", "permissions": ["review", "block", "read_all"]},
        ],
        "tools_policy": {"allowed": ["read_file", "write_project", "run_tests", "block"], "forbidden": ["publish", "network", "write_protected"]},
        "quality_standard": {"required_gates": ["unit_tests", "integration_tests"], "min_tests": 1, "block_untested": True},
        "keywords": {
            "اختبار": 3.5, "اختبارات": 3.5, "تغطية": 3, "جودة": 2.5, "فحص": 2,
            "test": 3.5, "tests": 3.5, "qa": 3.5, "coverage": 3, "unit test": 3.5,
            "integration": 2.5, "assert": 2.5,
        },
        "consult_triggers": [],
    },
    {
        "key": "technical_documentation",
        "name_ar": "قسم التوثيق الفني",
        "name_en": "Technical Documentation Department",
        "mandate": "كتابة ما يمكن التحقق منه: دليل، شرح، توثيق واجهة، وكل جملة لها مصدر.",
        "concrete_worker": True,
        "manager": {
            "title": "مدير قسم التوثيق",
            "decides": ["الجمهور", "ما يُكتب", "ما لا يُدعم بدليل فيُحذف", "لغة الوثيقة"],
            "escalates_to": "brain.central",
        },
        "agents": [
            {"id": "doc.writer", "role": "الكتابة", "permissions": ["write_docs"]},
            {"id": "doc.verifier", "role": "التحقق من كل جملة بمصدرها", "permissions": ["read_all", "review"]},
        ],
        "tools_policy": {"allowed": ["read_file", "write_docs", "kb_read"], "forbidden": ["write_project", "publish", "network"]},
        "quality_standard": {"required_gates": ["docs_evidence"], "every_claim_needs_source": True},
        "keywords": {
            "توثيق": 3.5, "دليل": 3, "شرح": 2.5, "وثيقة": 3, "اكتب لي": 2, "readme": 3.5,
            "documentation": 3.5, "docs": 3, "manual": 3, "guide": 3, "تقرير": 2,
        },
        "consult_triggers": [],
    },
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for spec in DEPARTMENTS:
        path = OUT / f"{spec['key']}.json"
        path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(DEPARTMENTS)} department specs to {OUT}")


if __name__ == "__main__":
    main()
