"""اختبارات التقييم: مجموعة أسئلة حقيقية، قياس فعلي، وفشل مكشوف لا مخفي."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from brain.knowledge_engine import KnowledgeEngine
from brain.knowledge_engine.eval_set import load_set, write_set
from brain.knowledge_engine.evaluator import RUNS_DIR, evaluate, gold_chunks

CORPUS_DB = Path(__file__).resolve().parent.parent / "data" / "knowledge" / "knowledge.db"


def corpus_ready() -> bool:
    return CORPUS_DB.exists()


@unittest.skipUnless(corpus_ready(), "المجموعة غير محمّلة: شغّل python3 -m brain knowledge corpus أولاً")
class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = load_set()
        cls.engine = KnowledgeEngine(project="general")
        cls.report = evaluate(cls.engine, cls.items, run_name="test_run")

    def test_eval_set_has_at_least_one_hundred_questions(self):
        self.assertGreaterEqual(len(self.items), 100)
        types = {item["type"] for item in self.items}
        self.assertEqual(types, {"answerable", "unanswerable", "trap"})
        langs = {item["lang"] for item in self.items}
        self.assertEqual(langs, {"en", "ar"})
        specialties = {item["specialty"] for item in self.items}
        self.assertGreaterEqual(len(specialties), 5)

    def test_every_gold_anchor_resolves_to_a_real_chunk(self):
        missing = []
        for item in self.items:
            if item["type"] == "unanswerable":
                continue
            if not gold_chunks(self.engine.store, item["gold_url"], item["gold_anchor"]):
                missing.append(item["id"])
        self.assertEqual(missing, [], f"مقاطع ذهبية غير موجودة: {missing}")

    def test_all_four_metrics_are_computed(self):
        answerable = self.report["answerable"]
        for key in ("precision_at_3", "recall_at_5", "mrr", "ndcg_at_5"):
            self.assertIn(key, answerable)
            self.assertGreaterEqual(answerable[key], 0.0)
            self.assertLessEqual(answerable[key], 1.0)

    def test_no_source_monopolises_the_results(self):
        self.assertLessEqual(self.report["max_source_share"], 0.5)
        per_query = [max((e["returned"].count(url) for url in set(e["returned"])), default=0)
                     for e in self.report["per_item"] if e["returned"]]
        self.assertLessEqual(max(per_query), 3, "مصدر واحد احتل أكثر من ثلاثة مقاطع في نتيجة واحدة")

    def test_unanswerable_questions_are_measured_not_hidden(self):
        block = self.report["unanswerable"]
        self.assertEqual(block["count"], 12)
        self.assertIn("false_positive_rate", block)
        # الفشل مسجل بالاسم لا مخفي: كل سؤال لا جواب له له نتيجة صريحة
        unanswerable = [e for e in self.report["per_item"] if e["type"] == "unanswerable"]
        self.assertEqual(len(unanswerable), 12)
        for entry in unanswerable:
            self.assertIn("success", entry)

    def test_failures_are_listed_with_their_question(self):
        for failure in self.report["failures"]:
            self.assertTrue(failure["question"])
            self.assertTrue(failure["failure_reason"])

    def test_before_and_after_runs_are_both_recorded(self):
        evaluate(self.engine, self.items, run_name="test_before")
        evaluate(self.engine, self.items, run_name="test_after")
        for name in ("test_before", "test_after"):
            path = RUNS_DIR / f"{name}.json"
            self.assertTrue(path.exists(), f"نتيجة التشغيل {name} غير محفوظة")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertIn("answerable", data)
            self.assertIn("ts", data)

    def test_the_question_set_is_committed_before_running(self):
        from brain.knowledge_engine.eval_set import SET_FILE

        self.assertTrue(SET_FILE.exists(), "ملف الأسئلة يجب أن يكون محفوظاً قبل التشغيل")
        self.assertGreaterEqual(len(load_set()), 100)


class EvalSetIntegrityTests(unittest.TestCase):
    def test_set_can_be_rebuilt_deterministically(self):
        first = write_set()
        items_first = load_set()
        second = write_set()
        items_second = load_set()
        self.assertEqual(first, second)
        self.assertEqual([i["id"] for i in items_first], [i["id"] for i in items_second])

    def test_unanswerable_items_carry_no_gold_source(self):
        for item in load_set():
            if item["type"] == "unanswerable":
                self.assertEqual(item["gold_url"], "")
                self.assertEqual(item["gold_anchor"], "")


if __name__ == "__main__":
    unittest.main()
