"""قياس الاسترجاع: P@3 و R@5 و MRR و nDCG@5، مع تسجيل كل فشل."""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path

RUNS_DIR = Path(__file__).resolve().parent.parent.parent / "eval_runs"


def gold_chunks(store, url: str, anchor: str) -> set[str]:
    rows = store.conn.execute(
        "SELECT c.id, c.text FROM chunks c JOIN sources s ON s.id = c.source_id WHERE s.url = ?",
        (url,),
    ).fetchall()
    return {row["id"] for row in rows if anchor.lower() in row["text"].lower()}


def _ndcg(relevances: list[int], ideal_hits: int, k: int = 5) -> float:
    dcg = sum(rel / math.log2(index + 2) for index, rel in enumerate(relevances[:k]))
    ideal = sum(1 / math.log2(index + 2) for index in range(min(ideal_hits, k)))
    return dcg / ideal if ideal else 0.0


def evaluate(engine, items: list[dict], run_name: str = "baseline") -> dict:
    per_item = []
    for item in items:
        result = engine.search(item["question"], limit=5)
        urls = [r["url"] for r in result["results"]]
        chunk_ids = [r["chunk_id"] for r in result["results"]]
        entry = {"id": item["id"], "type": item["type"], "lang": item["lang"],
                 "specialty": item["specialty"], "question": item["question"],
                 "returned": urls[:5], "gold_url": item["gold_url"]}
        if item["type"] == "unanswerable":
            entry["success"] = len(result["results"]) == 0
            entry["failure_reason"] = "" if entry["success"] else "أرجع نتائج لسؤال لا جواب له"
        elif item["type"] == "trap":
            entry["success"] = bool(urls) and urls[0] == item["gold_url"]
            entry["failure_reason"] = "" if entry["success"] else "المصدر الأول ليس المصدر الصحيح للمعنى المقصود"
        else:
            gold = gold_chunks(engine.store, item["gold_url"], item["gold_anchor"])
            entry["gold_chunks"] = len(gold)
            entry["hits_at_3"] = sum(1 for cid in chunk_ids[:3] if cid in gold)
            entry["hits_at_5"] = sum(1 for cid in chunk_ids[:5] if cid in gold)
            entry["precision_at_3"] = entry["hits_at_3"] / 3
            entry["recall_at_5"] = min(1.0, entry["hits_at_5"] / max(1, len(gold)))
            entry["mrr"] = next((1 / (rank + 1) for rank, cid in enumerate(chunk_ids) if cid in gold), 0.0)
            entry["ndcg_at_5"] = _ndcg([1 if cid in gold else 0 for cid in chunk_ids], len(gold))
            entry["success"] = entry["mrr"] > 0
            if not entry["success"]:
                entry["failure_reason"] = "المقطع الذهبي لم يظهر في أول خمس نتائج"
        per_item.append(entry)

    answerable = [e for e in per_item if e["type"] == "answerable"]
    unanswerable = [e for e in per_item if e["type"] == "unanswerable"]
    traps = [e for e in per_item if e["type"] == "trap"]

    def mean(rows, key):
        return round(sum(r[key] for r in rows) / len(rows), 4) if rows else 0.0

    def subset(lang=None):
        rows = [e for e in answerable if lang is None or e["lang"] == lang]
        return {"count": len(rows), "precision_at_3": mean(rows, "precision_at_3"),
                "recall_at_5": mean(rows, "recall_at_5"), "mrr": mean(rows, "mrr"),
                "ndcg_at_5": mean(rows, "ndcg_at_5"),
                "success_rate": round(sum(1 for r in rows if r["success"]) / len(rows), 4) if rows else 0.0}

    source_counts: dict[str, int] = {}
    for entry in per_item:
        for url in entry["returned"]:
            source_counts[url] = source_counts.get(url, 0) + 1
    total_results = sum(source_counts.values()) or 1

    report = {
        "run": run_name,
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "items": len(items),
        "answerable": subset(),
        "answerable_en": subset("en"),
        "answerable_ar": subset("ar"),
        "unanswerable": {"count": len(unanswerable),
                         "correct_refusals": sum(1 for e in unanswerable if e["success"]),
                         "false_positive_rate": round(
                             sum(1 for e in unanswerable if not e["success"]) / len(unanswerable), 4)
                         if unanswerable else 0.0},
        "traps": {"count": len(traps), "correct_source": sum(1 for e in traps if e["success"]),
                  "accuracy": round(sum(1 for e in traps if e["success"]) / len(traps), 4) if traps else 0.0},
        "source_share": {url: round(count / total_results, 3) for url, count in
                         sorted(source_counts.items(), key=lambda kv: -kv[1])},
        "max_source_share": round(max(source_counts.values()) / total_results, 3) if source_counts else 0.0,
        "failures": [e for e in per_item if not e["success"]],
        "per_item": per_item,
    }
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    (RUNS_DIR / f"{run_name}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1),
                                               encoding="utf-8")
    return report
