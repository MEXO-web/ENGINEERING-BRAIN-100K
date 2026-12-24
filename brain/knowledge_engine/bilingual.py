"""توسيع الاستعلام العربي بمصطلحات إنجليزية عامة (معجم ثنائي اللغة، لا نموذج)."""
from __future__ import annotations

GLOSSARY = {
    "أداء": ["performance"], "اداء": ["performance"], "سرعة": ["speed", "performance"],
    "اختبار": ["test"], "اختبارات": ["tests"], "جودة": ["quality"],
    "قاعدة بيانات": ["database"], "بيانات": ["data"], "جدول": ["table"], "فهرس": ["index"],
    "استعلام": ["query", "select"], "صفوف": ["rows"], "ترتيب": ["order"],
    "شبكة": ["network"], "طلب": ["request"], "استجابة": ["response"], "خادم": ["server"],
    "خطأ": ["error"], "أخطاء": ["errors"], "ذاكرة": ["memory"], "رندر": ["render"],
    "ترخيص": ["license"], "مصدر": ["source"], "توثيق": ["documentation"],
    "أمان": ["security"], "ثغرة": ["vulnerability"], "تشفير": ["encryption"],
    "دالة": ["function"], "كود": ["code"], "ملف": ["file"], "تشغيل": ["run"],
    "تكرار": ["duplicate"], "نسخة": ["copy"], "تاريخ": ["date"],
}


def expand(query: str) -> list[str]:
    lowered = query.lower()
    additions: list[str] = []
    for arabic, english in GLOSSARY.items():
        if arabic in lowered:
            additions.extend(english)
    seen = set()
    unique = []
    for term in additions:
        if term not in seen:
            seen.add(term)
            unique.append(term)
    return unique
