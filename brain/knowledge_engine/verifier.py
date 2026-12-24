"""التحقق من الدليل: المصدر يُفتح، الاقتباس يُطابق، والدعم يُقاس معجمياً لا استنتاجياً."""
from __future__ import annotations

import re

from .chunker import extract

NORMALIZE = re.compile(r"\s+")


def _normal(text: str) -> str:
    return NORMALIZE.sub(" ", (text or "")).strip().lower()


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[\w\u0600-\u06FF]+", _normal(text)) if len(t) > 2}


class EvidenceVerifier:
    """يفرّق بين ثلاثة أشياء لا تُخلط: المصدر موجود، الاقتباس موجود، والدعم مُثبت."""

    ENTAILMENT_NOTE = (
        "الفحص هنا معجمي وقربي فقط: يقيس تطابق الكلمات وقر بها. "
        "هو لا يثبت أن الاقتباس يستلزم الادعاء منطقياً، ولذلك لا يُسمى تحقق دعم."
    )

    def __init__(self, store, fetcher):
        self.store = store
        self.fetcher = fetcher

    def verify(self, claim: str, url: str, quote: str | None = None) -> dict:
        fetched = self.fetcher.fetch(url, force=True)
        self.store.log_fetch(url, fetched["host"], fetched["status"] or 0, fetched["bytes"],
                             fetched["robots_allowed"], fetched["cached"], fetched["error"])
        detail: dict = {
            "url": url,
            "http_status": fetched["status"],
            "robots_allowed": fetched["robots_allowed"],
            "error": fetched["error"],
            "entailment_established": False,
            "entailment_note": self.ENTAILMENT_NOTE,
        }

        if not fetched["status"] or fetched["status"] >= 400:
            verdict = "source_unreachable"
            detail["reason"] = f"المصدر لم يستجب: {fetched['error'] or fetched['status']}"
            self.store.log_verification(claim, url, quote or "", verdict, detail)
            return {"verdict": verdict, "claim": claim, **detail}

        page = _normal(extract(fetched["text"])["text"])
        detail["page_chars"] = len(page)

        if quote:
            found = _normal(quote) in page
            detail["quote_found"] = found
            if not found:
                verdict = "quote_not_found"
                detail["reason"] = "الصفحة استجابت لكنها لا تحتوي الاقتباس"
                self.store.log_verification(claim, url, quote, verdict, detail)
                return {"verdict": verdict, "claim": claim, **detail}

            claim_terms = _tokens(claim)
            quote_terms = _tokens(quote)
            overlap = len(claim_terms & quote_terms) / max(1, len(claim_terms))
            proximity = 0
            normalized_quote = _normal(quote)
            for term in claim_terms:
                index = normalized_quote.find(term)
                if index >= 0:
                    near = normalized_quote[max(0, index - 80): index + 80]
                    proximity += sum(1 for other in claim_terms if other != term and other in near)
            detail["lexical_overlap"] = round(overlap, 3)
            detail["proximity_hits"] = proximity
            detail["support_level"] = (
                "strong_lexical" if overlap >= 0.6 and proximity >= 2
                else "weak_lexical" if overlap >= 0.25
                else "no_lexical_overlap"
            )
            verdict = ("quote_found_support_unproven" if detail["support_level"] != "no_lexical_overlap"
                       else "quote_found_claim_unsupported")
            detail["reason"] = (
                "الاقتباس موجود حرفياً في الصفحة، لكن الدعم المنطقي غير مثبت: "
                f"تداخل معجمي {detail['lexical_overlap']}، ولا يوجد استلزام آلي في النظام"
            )
            self.store.log_verification(claim, url, quote, verdict, detail)
            return {"verdict": verdict, "claim": claim, **detail}

        detail["reason"] = "المصدر موجود، ولم يُطلب اقتباس"
        self.store.log_verification(claim, url, quote or "", "source_reachable", detail)
        return {"verdict": "source_reachable", "claim": claim, **detail}
