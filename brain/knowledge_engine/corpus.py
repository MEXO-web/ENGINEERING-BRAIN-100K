"""مجموعة مصادر مختارة يدوياً، مع فحص الترخيص والشروط قبل الفهرسة.

احترام robots.txt لا يعني السماح بإعادة الاستخدام: كل مصدر يحمل فحص ترخيص مستقلاً،
وإن لم يكن الترخيص يسمح بإعادة الاستخدام لا يُفهرس المحتوى ويُسجل السبب.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

CORPUS_FILE = Path(__file__).resolve().parent / "corpus.jsonl"

CORPUS = [
    {"url": "https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices",
     "specialty": "graphics", "license": "CC BY-SA 2.5",
     "license_ref": "https://developer.mozilla.org/en-US/docs/MDN/Writing_guidelines/Attrib_copyright_license",
     "reuse_permitted": True, "note": "نسبة المصدر مطلوبة؛ يُستخدم للاختبار المحلي مع تسجيل النسبة"},
    {"url": "https://docs.python.org/3/library/unittest.html", "specialty": "testing",
     "license": "PSF License", "license_ref": "https://docs.python.org/3/license.html",
     "reuse_permitted": True, "note": "ترخيص PSF يسمح بالإعادة مع حفظ النسبة والنص"},
    {"url": "https://www.sqlite.org/lang_select.html", "specialty": "database",
     "license": "Public Domain", "license_ref": "https://www.sqlite.org/copyright.html",
     "reuse_permitted": True, "note": "SQLite في الملك العام"},
    {"url": "https://www.postgresql.org/docs/current/indexes-intro.html", "specialty": "database",
     "license": "PostgreSQL License", "license_ref": "https://www.postgresql.org/about/licence/",
     "reuse_permitted": True, "note": "ترخيص PostgreSQL المتساهل"},
    {"url": "https://www.rfc-editor.org/rfc/rfc9110.html", "specialty": "networking",
     "license": "IETF Trust Legal Provisions",
     "license_ref": "https://www.rfc-editor.org/copyright/",
     "reuse_permitted": True, "note": "نص RFC يُنشر كاملاً بموجب شروط IETF Trust"},
    {"url": "https://git-scm.com/docs/git-commit", "specialty": "programming",
     "license": "GPL-2.0 (documentation)", "license_ref": "https://git-scm.com/about",
     "reuse_permitted": False,
     "note": "GPLv2: إعادة الاستخدام تفرض شروط الترخيص نفسه؛ لم أتحقق من التفاصيل، فلم تُفهرس"},
]


def check_and_record(engine) -> list[dict]:
    results = []
    for entry in CORPUS:
        record = dict(entry)
        record["checked_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if not entry["reuse_permitted"]:
            record["indexed"] = False
            record["reason"] = entry["note"]
            results.append(record)
            continue
        collected = engine.collect(entry["url"], license_hint=entry["license"])
        record["indexed"] = bool(collected.get("collected"))
        record["source_id"] = collected.get("source_id")
        record["chunks"] = collected.get("chunks_total", 0)
        record["reason"] = collected.get("error", "")
        results.append(record)
    CORPUS_FILE.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in results) + "\n", encoding="utf-8")
    return results
