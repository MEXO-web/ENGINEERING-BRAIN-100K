"""تشخيص السبب الجذري لكل فشل على سلسلة من سبع مراحل، والتوقف عند أول انكسار."""
from __future__ import annotations

from .chunker import extract
from .retriever import _tokens

CHAIN = [
    "answer_not_in_source",      # الإجابة غير موجودة في المصدر الأصلي
    "source_not_collected",      # المصدر لم يُجمع
    "chunk_missing_in_db",       # المقطع غير موجود في قاعدة البيانات
    "chunk_missing_in_index",    # المقطع غير موجود في الفهرس
    "chunking_lost_context",     # التقسيم أضاع السياق
    "ranking_failure",           # الترتيب
    "ambiguous_or_imprecise",    # السؤال غامض أو المرجع غير دقيق
]


def _page_text(store, url: str) -> str:
    row = store.conn.execute("SELECT id FROM sources WHERE url = ?", (url,)).fetchone()
    if row is None:
        return ""
    chunks = store.conn.execute("SELECT text FROM chunks WHERE source_id = ?", (row["id"],)).fetchall()
    return " ".join(c["text"] for c in chunks)


def diagnose(engine, item: dict, top_urls: list[str], top_ids: list[str]) -> dict:
    store = engine.store
    url, anchor = item["gold_url"], item["gold_anchor"]
    source = store.conn.execute("SELECT * FROM sources WHERE url = ?", (url,)).fetchone()
    evidence = {}

    # 1) هل الإجابة موجودة في المصدر الأصلي؟
    cached = engine.fetcher.cached(url)
    page = extract(cached)["text"].lower() if cached else _page_text(store, url).lower()
    if cached is None:
        evidence["page_source"] = "chunks_only (لا نسخة مخزنة كاملة)"
    if anchor and page and anchor.lower() not in page:
        return {"root_cause": "answer_not_in_source", "evidence": {"anchor": anchor}}

    # 2) هل المصدر جُمع؟
    if source is None:
        return {"root_cause": "source_not_collected", "evidence": {"url": url}}

    # 3) هل المقطع في قاعدة البيانات؟
    rows = store.conn.execute("SELECT id, text FROM chunks WHERE source_id = ?",
                              (source["id"],)).fetchall()
    gold = [r for r in rows if anchor.lower() in r["text"].lower()] if anchor else []
    evidence["gold_chunks"] = len(gold)
    if not gold:
        return {"root_cause": "chunk_missing_in_db", "evidence": evidence}

    # 4) هل المقطع في الفهرس؟
    indexed = [r["id"] for r in gold if store.conn.execute(
        "SELECT 1 FROM chunks_fts WHERE chunk_id = ?", (r["id"],)).fetchone()]
    evidence["indexed_gold"] = len(indexed)
    if not indexed:
        return {"root_cause": "chunk_missing_in_index", "evidence": evidence}

    # 5) هل التقسيم أضاع السياق؟
    # المصطلحات هنا يجب أن تكون نفس مصطلحات الاسترجاع: تطبيع عربي + توسيع عربي-إنجليزي.
    # بدون التوسيع، كل سؤال عربي يُصنَّف "فقدان سياق" زوراً لأن كلماته العربية
    # لا يمكن أن تظهر في نص إنجليزي.
    from .bilingual import expand

    retriever = getattr(engine, "retriever", None)
    terms = (retriever._arabic_variants(_tokens(item["question"]))
             if retriever is not None else _tokens(item["question"]))
    for extra in expand(item["question"]):
        if extra not in terms:
            terms.append(extra)
    terms = [t for t in terms if len(t) > 2]
    containing = [r for r in gold if any(t in r["text"].lower() for t in terms)]
    evidence["gold_chunks_with_question_terms"] = len(containing)
    evidence["question_terms"] = len(terms)
    if not containing:
        return {"root_cause": "chunking_lost_context", "evidence": evidence}

    # 6) هل الترتيب هو المشكلة؟
    if any(r["id"] in top_ids for r in containing):
        return {"root_cause": "no_failure", "evidence": evidence}
    # 7) هل السؤال غامض أو المرجع غير دقيق؟ (المرساة موجودة في مقاطع كثيرة جداً)
    if len(gold) > 15 or len(terms) < 2:
        return {"root_cause": "ambiguous_or_imprecise",
                "evidence": {**evidence, "top_returned": top_urls[:2]}}
    return {"root_cause": "ranking_failure",
            "evidence": {**evidence, "top_returned": top_urls[:2]}}
