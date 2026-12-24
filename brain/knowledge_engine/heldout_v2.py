"""مجموعة اختبار جديدة، كُتبت بعد الانتهاء من العمل ومن محتوى المصادر نفسها.

تُجمّد ببصمتها وتُودَع قبل تشغيلها، وتُقاس مرة واحدة.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
FILE = BASE / "heldout_v2.jsonl"

MDN = "https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices"
PY = "https://docs.python.org/3/library/unittest.html"
SQLITE = "https://www.sqlite.org/lang_select.html"
PG = "https://www.postgresql.org/docs/current/indexes-intro.html"
RFC = "https://www.rfc-editor.org/rfc/rfc9110.html"

ITEMS = [
    ("H01", "answerable", "en", "networking", "What is an origin server responsible for?", RFC, "origin server"),
    ("H02", "answerable", "en", "networking", "What is a proxy in HTTP?", RFC, "proxy"),
    ("H03", "answerable", "en", "networking", "What does content negotiation select?", RFC, "content negotiation"),
    ("H04", "answerable", "en", "networking", "What is a media type used for?", RFC, "media type"),
    ("H05", "answerable", "en", "networking", "What is a gateway in HTTP?", RFC, "gateway"),
    ("H06", "answerable", "en", "networking", "What does the request target identify?", RFC, "request target"),
    ("H07", "answerable", "en", "networking", "How does a client make a request conditional on a validator?", RFC, "If-None-Match"),
    ("H08", "answerable", "en", "networking", "What is a trailer field?", RFC, "trailer"),
    ("H09", "answerable", "en", "database", "How do you group rows by a column?", SQLITE, "GROUP BY"),
    ("H10", "answerable", "en", "database", "What does a CROSS JOIN produce?", SQLITE, "CROSS JOIN"),
    ("H11", "answerable", "en", "database", "How do you give a result column another name?", SQLITE, "AS"),
    ("H12", "answerable", "en", "database", "What is a VALUES clause used for?", SQLITE, "VALUES"),
    ("H13", "answerable", "en", "database", "How do you restrict rows in a SELECT?", SQLITE, "WHERE"),
    ("H14", "answerable", "en", "testing", "How do you assert that a call raises an exception?", PY, "assertRaises"),
    ("H15", "answerable", "en", "testing", "How do you assert that a value is contained in a sequence?", PY, "assertIn"),
    ("H16", "answerable", "en", "testing", "What runs once for a whole test module?", PY, "setUpModule"),
    ("H17", "answerable", "en", "testing", "What class runs a test suite and reports results?", PY, "TextTestRunner"),
    ("H18", "answerable", "en", "testing", "How do you skip a test unconditionally?", PY, "skip"),
    ("H19", "answerable", "en", "graphics", "What should happen instead of ignoring WebGL errors?", MDN, "getError"),
    ("H20", "answerable", "en", "graphics", "What does the guide say about texture memory?", MDN, "texture"),
    ("H21", "answerable", "en", "graphics", "Which section of the WebGL guide covers raising visual quality?", MDN, "Improve quality"),
    ("H22", "answerable", "en", "database", "Why does the planner need updated statistics?", PG, "statistics"),
    ("H23", "answerable", "en", "database", "What happens to an index after it is created?", PG, "After an index is created"),
    ("H24", "answerable", "en", "database", "When does the system scan the entire table?", PG, "scan the entire"),
    ("H25", "answerable", "ar", "networking", "إيه وظيفة الخادم الأصلي في HTTP؟", RFC, "origin server"),
    ("H26", "answerable", "ar", "database", "إزاي أجمّع الصفوف حسب عمود؟", SQLITE, "GROUP BY"),
    ("H27", "answerable", "ar", "testing", "إزاي أتأكد إن نداء بيرفع استثناء؟", PY, "assertRaises"),
    ("H28", "answerable", "ar", "graphics", "إيه اللي المفروض يحصل بدل تجاهل أخطاء WebGL؟", MDN, "getError"),
    ("H29", "answerable", "ar", "database", "ليه محتاجين إحصائيات محدثة للمخطط؟", PG, "statistics"),
    ("H30", "answerable", "ar", "testing", "إزاي أتخطى اختبار بدون شرط؟", PY, "skip"),
    ("H31", "unanswerable", "en", "general", "What is the melting point of tungsten?", "", ""),
    ("H32", "unanswerable", "en", "general", "Who painted the ceiling of the Sistine Chapel?", "", ""),
    ("H33", "unanswerable", "en", "general", "How many moons does Jupiter have in 2026?", "", ""),
    ("H34", "unanswerable", "ar", "general", "إيه أطول نهر في العالم؟", "", ""),
    ("H35", "unanswerable", "ar", "general", "كام عدد سكان القاهرة؟", "", ""),
    ("H36", "trap", "en", "networking", "What does a proxy cache do for a request?", RFC, "proxy"),
    ("H37", "trap", "en", "database", "How is a table alias used in a query?", SQLITE, "AS"),
    ("H38", "trap", "en", "testing", "What does a test runner return after a run?", PY, "TextTestRunner"),
    ("H39", "trap", "ar", "database", "إيه معنى index في الاستعلام؟", PG, "index"),
    ("H40", "trap", "en", "graphics", "What does a texture unit bind to?", MDN, "texture"),
]


def write() -> dict:
    rows = [{"id": i[0], "type": i[1], "lang": i[2], "specialty": i[3], "question": i[4],
             "gold_url": i[5], "gold_anchor": i[6],
             "reference_answer": "غير محدد في هذه النسخة؛ التقييم يقيس استرجاع المقطع الذهبي"}
            for i in ITEMS]
    payload = "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in rows)
    FILE.write_text(payload + "\n", encoding="utf-8")
    return {"items": len(rows), "sha256": hashlib.sha256(payload.encode()).hexdigest()}


def load() -> list[dict]:
    if not FILE.exists():
        return []
    with open(FILE, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]
