"""تقسيم مجموعة التقييم إلى تطوير واختبار قبل أي تعديل على المحرك.

التقسيم ثابت ومحفوظ، ونصف الاختبار لا يُقاس إلا مرة واحدة في النهاية.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
SPLIT_FILE = BASE / "eval_split.json"
FROZEN_FILE = BASE / "eval_frozen.jsonl"


def freeze(items: list[dict]) -> dict:
    """يحفظ نسخة مجمّدة من الأسئلة ويُرجع بصمتها."""
    payload = "\n".join(json.dumps(item, ensure_ascii=False, sort_keys=True) for item in items)
    FROZEN_FILE.write_text(payload + "\n", encoding="utf-8")
    return {"items": len(items), "sha256": hashlib.sha256(payload.encode()).hexdigest()}


def split(items: list[dict]) -> dict:
    """تقسيم طبقي: داخل كل (نوع، لغة) يُوزّع بالتناوب بعد ترتيب المعرفات."""
    strata: dict[tuple, list[dict]] = {}
    for item in sorted(items, key=lambda i: i["id"]):
        strata.setdefault((item["type"], item["lang"]), []).append(item)
    dev, test = [], []
    for key in sorted(strata):
        for index, item in enumerate(strata[key]):
            (dev if index % 2 == 0 else test).append(item)
    return {
        "dev": [item["id"] for item in dev],
        "test": [item["id"] for item in test],
        "frozen": freeze(items),
        "counts": {
            "dev": len(dev), "test": len(test),
            "dev_answerable": sum(1 for i in dev if i["type"] == "answerable"),
            "test_answerable": sum(1 for i in test if i["type"] == "answerable"),
            "dev_ar": sum(1 for i in dev if i["lang"] == "ar"),
            "test_ar": sum(1 for i in test if i["lang"] == "ar"),
            "dev_unanswerable": sum(1 for i in dev if i["type"] == "unanswerable"),
            "test_unanswerable": sum(1 for i in test if i["type"] == "unanswerable"),
            "dev_trap": sum(1 for i in dev if i["type"] == "trap"),
            "test_trap": sum(1 for i in test if i["type"] == "trap"),
        },
    }


def write_split(items: list[dict]) -> dict:
    result = split(items)
    SPLIT_FILE.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


def load_split() -> dict:
    return json.loads(SPLIT_FILE.read_text(encoding="utf-8"))


def half(items: list[dict], which: str) -> list[dict]:
    ids = set(load_split()[which])
    return [item for item in items if item["id"] in ids]
