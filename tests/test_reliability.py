"""اختبارات حماية التقييم: تجميد المجموعة، فصل التطوير عن الاختبار، وقياس الامتناع."""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

from brain.knowledge_engine.eval_set import load_set
from brain.knowledge_engine.split import FROZEN_FILE, SPLIT_FILE, load_split, half

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "eval_runs"


class SplitIntegrityTests(unittest.TestCase):
    def test_split_file_exists_and_halves_are_disjoint(self):
        self.assertTrue(SPLIT_FILE.exists(), "ملف التقسيم غير محفوظ")
        data = load_split()
        dev, test = set(data["dev"]), set(data["test"])
        self.assertEqual(dev & test, set(), "تسريب بين التطوير والاختبار")
        self.assertEqual(len(dev) + len(test), len(load_set()))

    def test_frozen_copy_matches_the_live_question_set(self):
        items = load_set()
        payload = "\n".join(json.dumps(i, ensure_ascii=False, sort_keys=True) for i in items)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        self.assertEqual(digest, load_split()["frozen"]["sha256"],
                         "مجموعة الأسئلة تغيّرت بعد التجميد")

    def test_test_half_was_measured_once(self):
        runs = sorted(p.name for p in RUNS.glob("stage6_test*.json"))
        self.assertEqual(len(runs), 1, f"نصف الاختبار قيس أكثر من مرة: {runs}")
        dev_runs = sorted(p.name for p in RUNS.glob("stage6_dev*.json"))
        self.assertTrue(dev_runs, "لا يوجد تشغيل على نصف التطوير")

    def test_both_halves_are_reported_with_counts(self):
        data = json.loads((RUNS / "stage6_test_once.json").read_text(encoding="utf-8"))
        for key in ("answerable", "answerable_en", "answerable_ar", "unanswerable", "traps"):
            self.assertIn("count", data[key])
        self.assertEqual(
            data["answerable_en"]["count"] + data["answerable_ar"]["count"],
            data["answerable"]["count"],
            "الإنجليزية + العربية لا تساوي الإجمالي",
        )


class AbstentionTests(unittest.TestCase):
    def test_abstention_is_measured_as_precision_and_recall(self):
        data = json.loads((RUNS / "stage6_test_once.json").read_text(encoding="utf-8"))
        block = data["unanswerable"]
        self.assertIn("correct_refusals", block)
        self.assertIn("false_positive_rate", block)
        self.assertEqual(block["correct_refusals"] + round(
            block["false_positive_rate"] * block["count"]), block["count"])

    def test_abstention_experiments_are_recorded_with_their_cost(self):
        files = sorted(p.name for p in RUNS.glob("dev_abstain*.json")) + \
                sorted(p.name for p in RUNS.glob("dev_cov*.json")) + \
                sorted(p.name for p in RUNS.glob("dev_gen*.json"))
        self.assertGreaterEqual(len(files), 3, "تجارب الامتناع غير محفوظة")
        for name in files:
            data = json.loads((RUNS / name).read_text(encoding="utf-8"))
            self.assertIn("answerable_en", data)
            self.assertIn("answerable_ar", data)


class ArabicVariantTests(unittest.TestCase):
    def test_arabic_variants_are_measured_not_assumed(self):
        files = sorted(p.name for p in RUNS.glob("dev_V*.json"))
        self.assertGreaterEqual(len(files), 4, "تجارب العربية غير محفوظة")
        scores = {}
        for name in files:
            data = json.loads((RUNS / name).read_text(encoding="utf-8"))
            scores[name] = data["answerable_ar"]["success_rate"]
        self.assertIn(0.0, scores.values(), "يجب أن يظهر أن إيقاف التوسيع يُسقط العربية")


if __name__ == "__main__":
    unittest.main()
