"""نظام الثقة: ما ثبت، وما استُنتج، وما لم يُتحقق، ولماذا."""
from __future__ import annotations


def build_answer(claim: str, verification: dict, extra_sources: list[dict] | None = None) -> dict:
    verdict = verification["verdict"]
    established: list[str] = []
    inferences: list[str] = []
    unverified: list[str] = []
    reasons: list[str] = []

    if verification.get("http_status") and verification["http_status"] < 400:
        established.append(f"المصدر استجاب فعلياً (HTTP {verification['http_status']})")
    else:
        unverified.append("لم يستجب المصدر: لا يوجد دليل على وجود الصفحة")

    if verification.get("quote_found"):
        established.append("الاقتباس موجود حرفياً في نص الصفحة كما فُتحت الآن")
    elif verification.get("quote_found") is False:
        unverified.append("الاقتباس غير موجود في الصفحة")

    if verdict == "quote_found_support_unproven":
        inferences.append("يُحتمل أن الاقتباس يتصل بالادعاء، لكن الاستلزام غير مثبت آلياً")
        reasons.append("تداخل معجمي قوي، وهذا لا يساوي استلزاماً")
    elif verdict == "quote_found_claim_unsupported":
        unverified.append("الاقتباس لا يشترك مع الادعاء بما يكفي لعدّه دليلاً")
        reasons.append("تداخل معجمي ضعيف")
    elif verdict in {"quote_not_found", "source_unreachable"}:
        unverified.append("لا دليل صالح على الادعاء")

    if verdict in {"source_unreachable", "quote_not_found", "quote_found_claim_unsupported"}:
        level = "منخفضة"
        reasons.append("فشل التحقق الأساسي")
    elif verdict == "quote_found_support_unproven":
        level = "متوسطة"
        reasons.append("اقتباس حقيقي لكن الدعم غير مثبت")
    else:
        level = "منخفضة"
        reasons.append("لا اقتباس ولا دعم")

    return {
        "claim": claim,
        "verdict": verdict,
        "confidence": {"level": level, "reasons": reasons},
        "established_facts": established,
        "inferences": inferences,
        "evidence": {
            "url": verification.get("url"),
            "http_status": verification.get("http_status"),
            "quote_found": verification.get("quote_found"),
            "lexical_overlap": verification.get("lexical_overlap"),
            "support_level": verification.get("support_level"),
            "entailment_established": False,
            "entailment_note": verification.get("entailment_note"),
        },
        "sources": [verification.get("url")] + [s.get("url", "") for s in (extra_sources or [])],
        "limits": [
            "الفحص معجمي وقربي، ولا يثبت الاستلزام المنطقي.",
            "المصدر يُقرأ كما هو منشور الآن، وقد يتغير لاحقاً.",
            "لا يوجد تحليل دلالي ولا نموذج لغوي في النظام.",
        ],
        "could_not_verify": unverified,
    }
