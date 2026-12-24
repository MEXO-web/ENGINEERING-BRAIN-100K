"""الاسترجاع: بحث نصي (BM25) + حداثة + قرب العبارة. البحث الدلالي غير منفّذ."""
from __future__ import annotations

import math
import re
from datetime import datetime

# علامات الترقيم العربية (؟ ، ؛ ٪ ٫ ٬) كانت داخل النطاق \u0600-\u06FF فتلتصق
# بآخر كلمة: "SELECT؟" تصبح كلمة واحدة لا تطابق شيئاً. النطاق الآن: محارف الكلمة
# فقط + علامات التشكيل العربية (التي لا يحسبها \w)، والترقيم خارجها.
MARKS = "\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED"
TOKENS = re.compile(rf"(?:[^\W_]|[{MARKS}])+")
EDGE_MARKS = re.compile(rf"^[{MARKS}]+|[{MARKS}]+$")

# خريطة موضوعات صغيرة لكشف الأسئلة ذات القراءتين
TOPICS = {
    "performance": ["أداء", "اداء", "سرعة", "بطء", "performance", "latency"],
    "graphics": ["رندر", "رسوميات", "webgl", "graphics", "render", "كارت"],
    "testing": ["اختبار", "اختبارات", "جودة", "test", "unittest"],
    "security": ["أمان", "امان", "ثغرة", "security", "vulnerability"],
}


def _tokens(text: str) -> list[str]:
    """كلمات الاستعلام بعد فصل الترقيم. التشكيل يبقى داخل الكلمة ويُنزع من طرفيها."""
    out: list[str] = []
    for raw in TOKENS.findall(text or ""):
        token = EDGE_MARKS.sub("", raw).lower()
        # الأرقام المجردة ليست مصطلحاً: مطابقتها تُنتج نتائج كاذبة
        if len(token) > 1 and not token.isdigit():
            out.append(token)
    return out


class Retriever:
    """بحث نصي حقيقي. لا يدّعي دلالة: لا يوجد نموذج تضمين في النظام."""

    SEMANTIC_STATUS = {
        "implemented": False,
        "reason": "لا يوجد نموذج تضمين (embeddings) في هذه البيئة، فالبحث الدلالي غير منفّذ.",
    }

    def __init__(self, store, expand_arabic: bool = True, relevance_floor: bool = True,
                 arabic_mode: str = "off", abstain_below: float = 0.0,
                 abstain_coverage: float = 0.0, abstain_generic: bool = False,
                 span_weight: float = 0.0, title_weight: float = 0.0,
                 title_column_weight: float = 1.0, text_column_weight: float = 1.0,
                 stop_match: frozenset | set | None = None,
                 stop_proximity: frozenset | set | None = None):
        self.store = store
        self.expand_arabic = expand_arabic
        self.relevance_floor = relevance_floor
        self.arabic_mode = arabic_mode          # off | normalize | stem
        self.abstain_below = abstain_below      # عتبة الامتناع على أفضل درجة
        self.abstain_coverage = abstain_coverage  # عتبة الامتناع على نسبة تغطية كلمات السؤال
        self.abstain_generic = abstain_generic    # الامتناع إن طابق السؤال كلمات عامة فقط
        self.span_weight = span_weight            # وزن تجمع الكلمات في نافذة واحدة
        self.title_weight = title_weight          # وزن مطابقة عنوان المصدر (إشارة إضافية)
        self.title_column_weight = title_column_weight  # وزن عمود العنوان داخل bm25 نفسه
        self.text_column_weight = text_column_weight    # وزن عمود النص (للقياس والمقارنة)
        self.per_source_cap = 3                   # أقصى عدد مقاطع من مصدر واحد في النتيجة
        self.stop_match = frozenset(stop_match or ())          # كلمات تُستبعد من المطابقة فقط
        self.stop_proximity = frozenset(stop_proximity or ())  # كلمات تُستبعد من حساب القرب فقط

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

    def _span_coverage(self, text: str, terms: list[str], window: int = 120) -> float:
        """أفضل نافذة نصية: كم كلمة من السؤال تتجمع في نافذة واحدة (0..1)."""
        if not terms:
            return 0.0
        lowered = text.lower()
        best = 0
        for term in terms:
            start = lowered.find(term)
            while start >= 0:
                piece = lowered[start:start + window]
                found = sum(1 for other in terms if other in piece)
                best = max(best, found)
                start = lowered.find(term, start + 1)
        return best / len(terms)

    def _proximity(self, text: str, terms: list[str], window: int = 120) -> int:
        lowered = text.lower()
        hits = 0
        for term in terms:
            index = lowered.find(term)
            if index >= 0:
                near = lowered[max(0, index - window): index + window]
                hits += sum(1 for other in terms if other != term and other in near)
        return hits

    def _arabic_variants(self, terms: list[str]) -> list[str]:
        from .arabic import variants

        expanded: list[str] = []
        for term in terms:
            expanded.extend(variants(term, self.arabic_mode))
        seen, unique = set(), []
        for term in expanded:
            if term and term not in seen:
                seen.add(term)
                unique.append(term)
        return unique

    def document_frequency(self, term: str) -> int:
        row = self.store.conn.execute(
            "SELECT COUNT(*) AS n FROM chunks WHERE text LIKE ?", (f"%{term}%",)).fetchone()
        return int(row["n"])

    def _only_generic_terms(self, terms: list[str]) -> bool:
        """كل كلمات السؤال عامة (شائعة في المخزن) أو غير موجودة أصلاً: لا دليل كافٍ."""
        total = self.store.conn.execute("SELECT COUNT(*) AS n FROM chunks").fetchone()["n"] or 1
        common = [t for t in terms if self.document_frequency(t) >= total * 0.2]
        rare = [t for t in terms if self.document_frequency(t) == 0]
        return bool(terms) and len(common) + len(rare) == len(terms)

    def search(self, query: str, limit: int = 5) -> dict:
        terms = self._arabic_variants(_tokens(query))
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

        # الاستبعاد هنا قرار في الدرجة فقط: نص السؤال عند المستخدم لا يتغير.
        match_terms = [t for t in terms if t not in self.stop_match] or terms
        prox_terms = [t for t in terms if t not in self.stop_proximity] or terms
        match_query = " OR ".join(f'"{term}"' for term in match_terms)
        try:
            # أوزان أعمدة bm25 موضعية على كل الأعمدة بالترتيب: chunk_id (غير مفهرس)، text، title.
            # لذلك وزن العنوان هو الوسيط الثالث: bm25(fts, 1.0, 1.0, w_title). القيمة 1.0 = السلوك الأصلي.
            # (وسيطان فقط يعنيان وزن text، وقد قِيس ذلك وأُثبت أنه لا يمس العنوان.)
            rows = self.store.conn.execute(
                "SELECT f.chunk_id, f.text, f.title, bm25(chunks_fts, 1.0, ?, ?) AS score"
                " FROM chunks_fts f WHERE chunks_fts MATCH ? ORDER BY score LIMIT 40",
                (self.text_column_weight, self.title_column_weight, match_query),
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
            proximity = self._proximity(row["text"], prox_terms)
            span = self._span_coverage(row["text"], prox_terms)
            title_hit = sum(1 for term in terms if term in (row["title"] or "").lower())
            total = (lexical + recency * 0.5 + proximity * 0.2
                     + span * self.span_weight + title_hit * self.title_weight)
            reasons = [f"مطابقة نصية BM25 ({lexical:.3f})",
                       f"كلمات مطابقة في المقطع: {present}/{len(basis) if basis else 0}"]
            if expanded_terms:
                reasons.append("توسيع عربي-إنجليزي: " + "، ".join(expanded_terms[:4]))
            if self.arabic_mode != "off":
                reasons.append(f"تطبيع عربي: {self.arabic_mode}")
            if recency:
                reasons.append(f"مصدر أحدث تاريخاً ({chunk['published']})")
            if proximity:
                reasons.append(f"قرب الكلمات داخل المقطع ({proximity})")
            if span:
                reasons.append(f"تجمع كلمات السؤال في نافذة واحدة ({span:.2f})")
            if title_hit:
                reasons.append(f"كلمات السؤال في عنوان المصدر ({title_hit})")
            coverage = round(present / len(basis), 3) if basis else 0.0
            results.append({
                "coverage": coverage,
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
            if per_source.get(item["source_id"], 0) >= self.per_source_cap:
                continue
            per_source[item["source_id"]] = per_source.get(item["source_id"], 0) + 1
            diversified.append(item)
        results = diversified[:limit]
        if self.abstain_generic and self._only_generic_terms(terms):
            self.store.log_retrieval(query, 0, "abstained_generic", [])
            return {"query": query, "mode": "abstained", "semantic": self.SEMANTIC_STATUS,
                    "interpretations": interpretations, "results": [], "abstained": True,
                    "note": "امتناع: كل كلمات السؤال عامة أو غير موجودة، لا دليل كافٍ"}
        if self.abstain_coverage and results and results[0]["coverage"] < self.abstain_coverage:
            self.store.log_retrieval(query, 0, f"abstained_cov<{self.abstain_coverage}", [])
            return {"query": query, "mode": "abstained", "semantic": self.SEMANTIC_STATUS,
                    "interpretations": interpretations, "results": [], "abstained": True,
                    "best_coverage": results[0]["coverage"],
                    "note": "امتناع: تغطية كلمات السؤال في أفضل نتيجة تحت العتبة"}
        if self.abstain_below and results and results[0]["score"] < self.abstain_below:
            self.store.log_retrieval(query, 0, f"abstained<{self.abstain_below}", [])
            return {"query": query, "mode": "abstained", "semantic": self.SEMANTIC_STATUS,
                    "interpretations": interpretations, "results": [],
                    "abstained": True, "best_score": results[0]["score"],
                    "note": "امتناع: أفضل نتيجة تحت عتبة الصلة"}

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
