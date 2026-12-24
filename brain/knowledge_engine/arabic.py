"""تطبيع عربي وتجذيع خفيف، لقياس أثره لا لإضافته بلا دليل."""
from __future__ import annotations

import re

DIACRITICS = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0670\u06D6-\u06ED]")
PREFIXES = ["وال", "بال", "كال", "فال", "ال", "و", "ف", "ب", "ل", "ك"]
SUFFIXES = ["ها", "هم", "هن", "كم", "نا", "ات", "ون", "ين", "ية", "يه", "ه"]


def normalize(text: str) -> str:
    text = DIACRITICS.sub("", text or "")
    text = text.replace("\u0640", "")
    for src, dst in {"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ئ": "ي",
                     "ؤ": "و", "ة": "ه"}.items():
        text = text.replace(src, dst)
    return re.sub(r"\s+", " ", text).strip().lower()


def stem(word: str) -> str:
    if len(word) < 4:
        return word
    for prefix in PREFIXES:
        if word.startswith(prefix) and len(word) - len(prefix) >= 3:
            word = word[len(prefix):]
            break
    for suffix in SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    return word


def variants(word: str, mode: str) -> list[str]:
    """يرجع صيغ الكلمة حسب الوضع المطلوب."""
    if not re.search(r"[\u0600-\u06FF]", word):
        return [word]
    if mode == "off":
        return [word]
    normalized = normalize(word)
    if mode == "normalize":
        return [normalized]
    return [normalized, stem(normalized)]
