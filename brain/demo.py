"""Routing demonstration on real requests.

Every case names where it came from: a real message of Ahmed's, or a constructed case written to
exercise one routing shape that his own messages do not contain.
"""
from __future__ import annotations

import json

from .brain import CentralBrain

CASES = [
    {
        "id": "case1-cpp",
        "source": "اختبار القبول الذي حدده أحمد (رسالة 246761356)، بالشكل المطلوب",
        "text": "اكتب لي كود C++ فيه دالة بتحسب مجموع الأرقام في مصفوفة وتطبع الناتج",
        "expect_kind": "single",
        "expect_primary": "programming",
        "expect_consult": [],
    },
    {
        "id": "case2-architecture",
        "source": "اختبار القبول الذي حدده أحمد (رسالة 246761356)، بالشكل المطلوب",
        "text": "صمم معمارية النظام وحدد الطبقات والاعتماديات بين الوحدات",
        "expect_kind": "single",
        "expect_primary": "software_architecture",
        "expect_consult": [],
    },
    {
        "id": "case3-rnd",
        "source": "اختبار القبول الذي حدده أحمد (رسالة 246761356)، بالشكل المطلوب",
        "text": "اعمل بحث وتجربة على تقنية جديدة للرندر ونشوف تنفع ولا لأ",
        "expect_kind": "single",
        "expect_primary": "research_development",
        "expect_consult": [],
    },
    {
        "id": "case4-consultation",
        "source": "حالة الاستشارة التي طلبها أحمد (رسالة 246761356)",
        "text": "راجع مخطط قاعدة البيانات والاستعلامات من ناحية الأمان قبل التنفيذ",
        "expect_kind": "consultation",
        "expect_primary": "database_engineering",
        "expect_consult": ["cybersecurity"],
    },
    {
        "id": "split-db-docs",
        "source": "حالة مبنية لاختبار التقسيم: مهمتان مستقلتان في طلب واحد",
        "text": "اعمل قاعدة بيانات للطلبات واكتب التوثيق بتاعها",
        "expect_kind": "split",
        "expect_primary": "database_engineering",
        "expect_consult": [],
        "expect_invoked": ["database_engineering", "technical_documentation"],
    },
    {
        "id": "real-spec",
        "source": "رسالة أحمد 246725427 (مواصفة ENGINEERING BRAIN 100K) - نصه كما هو",
        "text": (
            "نريد بناء منظومة ذكاء اصطناعي هندسية متكاملة، تعمل كمصنع برمجيات احترافي متعدد التخصصات. "
            "إنشاء نظام يستقبل طلبات المستخدم، يفهمها، ويوجه كل طلب إلى القسم الهندسي المختص فقط، "
            "ثم ينفذ المهمة ويمررها عبر مراجعات واختبارات الجودة اللازمة."
        ),
        "expect_kind": "single",
        "expect_primary": "software_architecture",
        "expect_consult": [],
    },
    {
        "id": "real-bug-camera",
        "source": "شكوى أحمد عن العربية الملزوقة في الكاميرا، كما وردت في سياق رسائله",
        "text": "فيه خطأ بيخلي العربية تظهر ملزوقة في الكاميرا ولازم نعرف السبب الجذري",
        "expect_kind": "single",
        "expect_primary": "error_analysis",
        "expect_consult": [],
    },
    {
        "id": "real-numbers-image",
        "source": "رسالة أحمد 246223824 (ودي صورة من الأرقام اللي في ال prom)",
        "text": "ودي صورة من الأرقام اللي في ال prom بيطلع الصورة عاملة إزاي",
        "expect_kind": "unrouted",
        "expect_primary": "",
        "expect_consult": [],
        "expect_invoked": [],
    },
    {
        "id": "security-auth",
        "source": "حالة مبنية: طلب أمني صريح",
        "text": "فيه ثغرة في المصادقة ولازم نتأكد إن مفيش حقن SQL في الاستعلامات",
        "expect_kind": "single",
        "expect_primary": "cybersecurity",
        "expect_consult": [],
    },
    {
        "id": "performance-slow",
        "source": "حالة مبنية: طلب أداء صريح",
        "text": "الشاشة بطيئة جداً والأداء وحش، عايز تحسين السرعة والاستجابة",
        "expect_kind": "single",
        "expect_primary": "performance_engineering",
        "expect_consult": [],
    },
]


def evaluate_case(brain: CentralBrain, case: dict) -> dict:
    decision = brain.decide(case["text"])
    consultations = [c["department"] for c in decision.consultations]
    invoked = [step["department"] for step in decision.steps]
    expected_invoked = case.get("expect_invoked", [case["expect_primary"]] if case["expect_primary"] else [])
    passed = (
        decision.kind == case["expect_kind"]
        and decision.primary == case["expect_primary"]
        and consultations == case["expect_consult"]
        and invoked == expected_invoked
    )
    return {
        "id": case["id"],
        "source": case["source"],
        "request": case["text"],
        "kind": decision.kind,
        "primary": decision.primary,
        "consultations": consultations,
        "invoked": invoked,
        "ranked": [[d, s] for d, s in decision.classification.ranked[:3]],
        "evidence": [e.term for e in decision.classification.evidence[:5]],
        "expected": {
            "kind": case["expect_kind"],
            "primary": case["expect_primary"],
            "consultations": case["expect_consult"],
        },
        "passed": passed,
    }


def run_demo(json_output: bool = False) -> int:
    brain = CentralBrain()
    results = [evaluate_case(brain, case) for case in CASES]
    if json_output:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for item in results:
            mark = "نجح" if item["passed"] else "فشل"
            print(f"[{mark}] {item['id']}")
            print(f"   الطلب: {item['request'][:90]}")
            print(f"   النوع: {item['kind']}   القسم: {item['primary'] or 'لا يوجد'}"
                  + (f"   استشارة: {', '.join(item['consultations'])}" if item["consultations"] else ""))
            print(f"   أعلى ثلاثة: " + "، ".join(f"{d}={s}" for d, s in item["ranked"]))
            print(f"   الأدلة: {', '.join(item['evidence'])}")
            if not item["passed"]:
                print(f"   المتوقع: {item['expected']}")
            print()
        passed = sum(1 for item in results if item["passed"])
        print(f"النتيجة: {passed} من {len(results)} حالة توجيه صحيحة")
    return 0 if all(item["passed"] for item in results) else 1
