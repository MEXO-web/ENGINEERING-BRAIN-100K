"""الاسترجاع: بحث نصي (BM25) + حداثة + قرب العبارة. البحث الدلالي غير منفّذ."""
from __future__ import annotations

import math
import re
from datetime import datetime

TOKENS = re.compile(r"[\w\u0600-\u06FF]+")

# خريطة موضوعات صغيرة لكشف الأسئلة ذات القراءتين
TOPICS = {
    "performance": ["أداء", "اداء", "سرعة", "بطء", "performance", "latency"],
    "graphics": ["رندر", "رسوميات", "webgl", "graphics", "render", "كارت"],
    "testing": ["اختبار", "اختبارات", "جودة", "test", "unittest"],
    "security": ["أمان", "امان", "ثغرة", "security", "vulnerability"],
}


def _tokens(text: str) -> list[str]:
    # الأرقام المجردة ليست مصطلحاً: مطابقتها تُنتج نتائج كاذبة
    return [t.lower() for t in TOKENS.findall(text or "")
            if len(t) > 1 and not t.isdigit()]


class Retriever:
    """بحث نصي حقيقي. لا يدّعي دلالة: لا يوجد نموذج تضمين في النظام."""

    SEMANTIC_STATUS = {
        "implemented": False,
        "reason": "لا يوجد نموذج تضمين (embeddings) في هذه البيئة، فالبحث الدلالي غير منفّذ.",
    }

    def __init__(self, store, expand_arabic: bool = True, relevance_floor: bool = True):
        self.store = store
        self.expand_arabic = expand_arabic
        self.relevance_floor = relevance_floor

    # ---------- interpretations ----------

    def interpretations(self, query: str) -> list[dict]:
        found = []
        lowered = query.lower()
        for topic, words in TOPICS.items():
            if any(word in lowered for word in words):
                found.append({"topic": topic, "terms": words[:3]})
        return found

    # ---------- search ----------

    def _recency_bonus(self, published: str) -> float:
        if not published:
            return 0.0
        try:
            year = int(str(published)[:4])
        except ValueError:
            return 0.0
        return max(0.0, min(1.0, (year - 2015) / 12.0))

    def _proximity(self, text: str, terms: list[str], window: int = 120) -> int:
        lowered = text.lower()
        hits = 0
        for term in terms:
            index = lowered.find(term)
            if index >= 0:
                near = lowered[max(0, index - window): index + window]
                hits += sum(1 for other in terms if other != term and other in near)
        return hits

    def search(self, query: str, limit: int = 5) -> dict:
        terms = _tokens(query)
        original_terms = list(terms)
        expanded_terms: list[str] = []
        if self.expand_arabic:
            from .bilingual import expand

            expanded_terms = expand(query)
            for term in expanded_terms:
                if term not in terms:
                    terms.append(term)
        if not terms:
            self.store.log_retrieval(query, 0, "lexical", [])
            return {"query": query, "mode": "lexical", "semantic": self.SEMANTIC_STATUS,
                    "results": [], "note": "الاستعلام فارغ: لا توجد كلمات للبحث"}

        match_query = " OR ".join(f'"{term}"' for term in terms)
        try:
            rows = self.store.conn.execute(
                "SELECT f.chunk_id, f.text, f.title, bm25(chunks_fts) AS score"
                " FROM chunks_fts f WHERE chunks_fts MATCH ? ORDER BY score LIMIT 40",
                (match_query,),
            ).fetchall()
        except Exception:
            rows = []

        interpretations = self.interpretations(query)
        results = []
        for row in rows:
            chunk = self.store.conn.execute(
                "SELECT c.*, s.url, s.title AS source_title, s.published, s.license, s.accessed_at"
                " FROM chunks c JOIN sources s ON s.id = c.source_id WHERE c.id = ?",
                (row["chunk_id"],),
            ).fetchone()
            if chunk is None:
                continue
            text_lower = row["text"].lower()
            original = [t for t in original_terms if t in text_lower]
            expanded = [t for t in expanded_terms if t in text_lower]
            # في الاستعلام العربي تُقاس التغطية على المصطلحات الإنجليزية الموسّعة،
            # لأن النص المخزن إنجليزي؛ وإلا يُقاس على كلمات الطلب نفسها.
            basis = expanded if (expanded and len(expanded) >= len(original)) else original
            present = len(basis)
            needed = max(1, math.ceil(len(basis) * 0.6)) if basis else 1
            if present < needed:
                continue
            if self.relevance_floor:
                proximity_now = self._proximity(row["text"], basis)
                if len(basis) == 1 and text_lower.count(basis[0]) < 2:
                    continue  # مصطلح واحد يظهر مرة واحدة لا يكفي لعدّه نتيجة
                full = present == len(basis) and len(basis) > 0
                supported = present >= 2 and proximity_now >= 1
                if not (full or supported):
                    continue
            lexical = -float(row["score"]) if row["score"] is not None else 0.0
            recency = self._recency_bonus(chunk["published"])
            proximity = self._proximity(row["text"], terms)
            total = lexical + recency * 0.5 + proximity * 0.2
            reasons = [f"مطابقة نصية BM25 ({lexical:.3f})",
                       f"كلمات مطابقة في المقطع: {present}/{len(basis) if basis else 0}"]
            if expanded_terms:
                reasons.append("توسيع عربي-إنجليزي: " + "، ".join(expanded_terms[:4]))
            if recency:
                reasons.append(f"مصدر أحدث تاريخاً ({chunk['published']})")
            if proximity:
                reasons.append(f"قرب الكلمات داخل المقطع ({proximity})")
            results.append({
                "chunk_id": chunk["id"],
                "source_id": chunk["source_id"],
                "url": chunk["url"],
                "title": chunk["source_title"] or row["title"],
                "published": chunk["published"],
                "license": chunk["license"],
                "score": round(total, 4),
                "excerpt": row["text"][:280],
                "reasons": reasons,
            })
        results.sort(key=lambda item: -item["score"])
        # لا يسمح لمصدر واحد أن يملأ كل النتائج: ثلاثة مقاطع كحد أقصى لكل مصدر
        diversified: list[dict] = []
        per_source: dict[str, int] = {}
        for item in results:
            if per_source.get(item["source_id"], 0) >= 3:
                continue
            per_source[item["source_id"]] = per_source.get(item["source_id"], 0) + 1
            diversified.append(item)
        results = diversified[:limit]

        mode = "hybrid: نصي BM25 + حداثة + قرب" if results else "lexical"
        self.store.log_retrieval(query, len(results), mode, [i["topic"] for i in interpretations])
        return {
            "query": query,
            "mode": mode,
            "semantic": self.SEMANTIC_STATUS,
            "interpretations": interpretations,
            "results": results,
            "expanded_terms": expanded_terms,
            "note": "" if results else "لا توجد نتيجة مطابقة في المعرفة المخزنة",
        }
