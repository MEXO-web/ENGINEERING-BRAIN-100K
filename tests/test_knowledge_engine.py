"""اختبارات المرحلة الرابعة: عشرة اختبارات على بيانات حقيقية من الشبكة."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from brain.knowledge_engine import KnowledgeAccessError, KnowledgeEngine
from brain.knowledge_engine.store import KnowledgeStore

MDN_WEBGL = "https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices"
MDN_START = "https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/Tutorial/Getting_started_with_WebGL"
PY_DOCS = "https://docs.python.org/3/library/unittest.html"
REAL_QUOTE = "Your application should run without generating any WebGL errors"
UNRELATED_QUOTE = "Budget VRAM conservatively"


class KnowledgeEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.db = Path(cls.tmp.name) / "knowledge.db"
        cls.engine = KnowledgeEngine(project="general", db_path=cls.db, min_interval=0.2)
        cls.collected = {}
        # MDN لا تنشر تاريخ النشر في وسوم الصفحة، فالتاريخ يمرره المستدعي ويُسجل أن مصدره المستدعي
        cls.collected[MDN_WEBGL] = cls.engine.collect(MDN_WEBGL, published="2026-10-31",
                                                     license_hint="نسبة المصدر")
        cls.collected[PY_DOCS] = cls.engine.collect(PY_DOCS, license_hint="نسبة المصدر")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    # 1
    def test_existing_topic_is_found_in_a_trusted_source(self):
        result = self.engine.search("WebGL errors", limit=3)
        self.assertTrue(result["results"], "لم يُعثر على نتيجة لموضوع موجود في المصدر")
        top = result["results"][0]
        self.assertEqual(top["url"], MDN_WEBGL)
        self.assertGreater(top["score"], 0)
        self.assertTrue(top["reasons"], "لا يوجد سبب مكتوب لاختيار النتيجة")
        self.assertFalse(result["semantic"]["implemented"])

    # 2
    def test_unknown_topic_returns_no_result(self):
        result = self.engine.search("zzz quantum banana protocol 99", limit=3)
        self.assertEqual(result["results"], [])
        self.assertIn("لا توجد نتيجة", result["note"])

    # 3
    def test_http_200_without_the_quote_is_refused(self):
        answer = self.engine.answer(
            "التطبيق يجب ألا ينتج أخطاء WebGL",
            MDN_WEBGL,
            "this sentence is definitely not present on that page 12345",
        )
        self.assertEqual(answer["verdict"], "quote_not_found")
        self.assertEqual(answer["evidence"]["http_status"], 200)
        self.assertFalse(answer["evidence"]["quote_found"])
        self.assertIn("الاقتباس غير موجود في الصفحة", answer["could_not_verify"])

    # 4
    def test_quote_that_does_not_support_the_claim_is_not_called_support(self):
        answer = self.engine.answer("برج إيفل ارتفاعه ثلاثمائة وثلاثون متراً", MDN_WEBGL, UNRELATED_QUOTE)
        self.assertEqual(answer["verdict"], "quote_found_claim_unsupported")
        self.assertTrue(answer["evidence"]["quote_found"])
        self.assertFalse(answer["evidence"]["entailment_established"])
        self.assertIn("لا يثبت أن الاقتباس يستلزم الادعاء", answer["evidence"]["entailment_note"])
        self.assertEqual(answer["confidence"]["level"], "منخفضة")

    # 4b
    def test_a_related_quote_is_reported_as_unproven_support_not_as_proof(self):
        answer = self.engine.answer(
            "your application should run without generating any webgl errors",
            MDN_WEBGL,
            REAL_QUOTE,
        )
        self.assertEqual(answer["verdict"], "quote_found_support_unproven")
        self.assertFalse(answer["evidence"]["entailment_established"])
        self.assertIn("الدعم غير مثبت", " ".join(answer["confidence"]["reasons"]))
        self.assertTrue(answer["established_facts"])

    # 5
    def test_fabricated_source_is_refused_and_logged(self):
        answer = self.engine.answer("ادعاء بلا مصدر", "https://example.invalid/not-a-real-page", "x")
        self.assertEqual(answer["verdict"], "source_unreachable")
        failures = [v for v in self.engine.store.verifications() if v["verdict"] == "source_unreachable"]
        self.assertTrue(failures, "فشل التحقق لم يُسجل")

    # 6
    def test_dead_source_is_refused(self):
        answer = self.engine.answer(
            "صفحة غير موجودة",
            "https://developer.mozilla.org/en-US/docs/This_Page_Does_Not_Exist_98765",
            "x",
        )
        self.assertEqual(answer["verdict"], "source_unreachable")
        self.assertEqual(answer["evidence"]["http_status"], 404)

    # 7
    def test_duplicate_source_is_not_stored_twice(self):
        again = self.engine.collect(MDN_WEBGL, license_hint="نسبة المصدر")
        self.assertTrue(again["duplicate"])
        self.assertEqual(again["chunks_added"], 0)
        self.assertEqual(again["chunks_total"], self.collected[MDN_WEBGL]["chunks_total"])
        urls = [s["url"] for s in self.engine.sources()]
        self.assertEqual(urls.count(MDN_WEBGL), 1)

    # 8
    def test_newer_source_outranks_older_on_the_same_topic(self):
        old = self.engine.collect(MDN_START, published="2019-04-01", license_hint="نسبة المصدر")
        self.assertTrue(old["collected"], old)
        self.assertEqual(old["published"], "2019-04-01")
        result = self.engine.search("WebGL", limit=10)
        urls = [r["url"] for r in result["results"]]
        self.assertIn(MDN_START, urls)
        self.assertIn(MDN_WEBGL, urls)
        newest = next(r for r in result["results"] if r["url"] == MDN_WEBGL)
        oldest = next(r for r in result["results"] if r["url"] == MDN_START)
        self.assertGreater(newest["score"], oldest["score"])
        self.assertIn("أحدث تاريخاً", " ".join(newest["reasons"] + oldest["reasons"]))

    # 9
    def test_a_question_with_more_than_one_interpretation_is_shown_as_such(self):
        result = self.engine.search("أداء الرندر", limit=5)
        topics = [item["topic"] for item in result["interpretations"]]
        self.assertGreaterEqual(len(topics), 2)
        self.assertIn("performance", topics)
        self.assertIn("graphics", topics)

    # 10
    def test_unauthorised_access_to_knowledge_is_refused_and_logged(self):
        with self.assertRaises(KnowledgeAccessError):
            KnowledgeStore(self.db, project="someone-elses-project", actor="guest",
                           allowed_projects=("general",))
        store = KnowledgeStore(self.db, project="general", actor="guest",
                               allowed_projects=("general",))
        with self.assertRaises(KnowledgeAccessError):
            store._check_project("someone-elses-project", "read")
        denied = [e for e in store.access_entries() if e["outcome"] == "denied"]
        self.assertTrue(denied, "محاولة الوصول المرفوضة لم تُسجل")

    # extra: the request log is real and names the hosts we contacted
    def test_request_log_names_hosts_and_counts(self):
        log = self.engine.request_log()
        self.assertGreater(log["total_requests"], 0)
        self.assertIn("developer.mozilla.org", log["hosts"])
        self.assertTrue(any(entry["robots_allowed"] == 1 for entry in log["fetches"]),
                        "لم يُسجل أي جلب مسموح بـ robots")


if __name__ == "__main__":
    unittest.main()
