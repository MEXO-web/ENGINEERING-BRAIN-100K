"""تصنيف الكلمات الوظيفية إلى ثلاث مجموعات، وقرار الاستبعاد على مستوى الترتيب فقط.

القاعدة: لا تُحذف كلمة تُغيّر معنى السؤال (نفي، شرط، مقارنة، ترتيب زمني).
والاستبعاد قرار في الدرجة، لا إعادة كتابة لسؤال المستخدم: نص السؤال يبقى كما هو.
"""
from __future__ import annotations

LOW_VALUE = [
    # أدوات وحروف لا تحمل معنى في هذه الأسئلة
    "the", "of", "in", "by", "from", "and", "or", "is", "are", "was", "were",
    "be", "been", "an", "a", "with", "on", "at", "that", "this", "it", "as",
    "you", "your", "we", "i", "me", "my", "its", "their", "there",
    # أفعال مساعدة وأدوات سؤال لا تفصل بين مقطعين
    "do", "does", "did", "can", "could", "should", "would", "have", "has", "had",
    "how", "what", "why", "when", "where", "which", "who",
]

LOGICAL = [
    # نفي
    "not", "no", "never", "without", "except", "unless", "nor", "none", "cannot",
    # مقارنة وترجيح
    "more", "less", "most", "least", "than", "only", "both", "either", "neither",
    "same", "different", "difference", "versus", "vs", "between", "compare",
    # ترتيب زمني أو موضعي يغيّر المعنى
    "before", "after", "first", "last", "next", "previous", "initial", "final",
    "one", "two", "three", "single", "multiple", "any", "all", "each", "every",
]

TECHNICAL = [
    # كلمات تبدو وظيفية لكنها مصطلح في هذه الأسئلة
    "default", "value", "type", "kind", "name", "mode", "level", "size", "count",
]

GROUPS = {"low_value": LOW_VALUE, "logical": LOGICAL, "technical": TECHNICAL}

# ما يُسمح باستبعاده من المطابقة أو من القرب: المجموعة الأولى فقط.
DROPPABLE = frozenset(LOW_VALUE)

# تأكيد صريح أن كلمات المعنى ليست قابلة للاستبعاد
PROTECTED = frozenset(LOGICAL + TECHNICAL)
assert not (DROPPABLE & PROTECTED), "كلمة محمية لا يجوز أن تكون قابلة للاستبعاد"


def classify(word: str) -> str:
    for name, words in GROUPS.items():
        if word in words:
            return name
    return "content"
