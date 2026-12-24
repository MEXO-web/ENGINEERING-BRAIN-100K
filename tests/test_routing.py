"""اختبارات التوجيه المتخصص: الحالات الثلاث التي حددها أحمد، والاستشارة، والتقسيم، والرفض."""
from __future__ import annotations

import unittest

from brain.brain import CentralBrain
from brain.classifier import Classifier, normalize
from brain.departments import DepartmentRegistry
from brain.router import Router

ALL_DEPARTMENTS = DepartmentRegistry().keys()


class RoutingAcceptanceTests(unittest.TestCase):
    """الحالات الثلاث التي طلبها أحمد: كل طلب يذهب لقسم واحد فقط."""

    @classmethod
    def setUpClass(cls):
        cls.brain = CentralBrain()

    def assert_single_department(self, text: str, expected: str) -> None:
        decision = self.brain.decide(text)
        invoked = [step["department"] for step in decision.steps]
        self.assertEqual(decision.kind, "single", decision.rationale)
        self.assertEqual(decision.primary, expected, decision.rationale)
        self.assertEqual(invoked, [expected])
        self.assertEqual(len(invoked), 1, "أكثر من قسم شُغّل على طلب واحد")
        others = [d for d in ALL_DEPARTMENTS if d != expected]
        for department in others:
            self.assertNotIn(department, invoked)
        # the choice must rest on evidence, not on a tie
        scores = dict(decision.classification.ranked)
        runner_up = max((s for d, s in scores.items() if d != expected), default=0.0)
        self.assertLess(runner_up, scores[expected])
        self.assertTrue(decision.classification.evidence, "لا يوجد دليل مكتوب على الاختيار")

    def test_cpp_programming_request_goes_to_programming_only(self):
        self.assert_single_department(
            "اكتب لي كود C++ فيه دالة بتحسب مجموع الأرقام في مصفوفة وتطبع الناتج",
            "programming",
        )

    def test_architecture_design_request_goes_to_architecture_only(self):
        self.assert_single_department(
            "صمم معمارية النظام وحدد الطبقات والاعتماديات بين الوحدات",
            "software_architecture",
        )

    def test_rnd_request_goes_to_rnd_only(self):
        self.assert_single_department(
            "اعمل بحث وتجربة على تقنية جديدة للرندر ونشوف تنفع ولا لأ",
            "research_development",
        )


class ConsultationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.brain = CentralBrain()

    def test_database_review_asks_cybersecurity_for_consultation(self):
        decision = self.brain.decide(
            "راجع مخطط قاعدة البيانات والاستعلامات من ناحية الأمان قبل التنفيذ"
        )
        self.assertEqual(decision.kind, "consultation")
        self.assertEqual(decision.primary, "database_engineering")
        self.assertEqual([c["department"] for c in decision.consultations], ["cybersecurity"])
        # the consultation must not turn into a second department running the task
        self.assertEqual([step["department"] for step in decision.steps], ["database_engineering"])
        self.assertIn("الاستشارة لا تنقل المسؤولية", decision.rationale)


class SplitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.brain = CentralBrain()

    def test_two_tasks_split_in_order(self):
        decision = self.brain.decide("اعمل قاعدة بيانات للطلبات واكتب التوثيق بتاعها")
        self.assertEqual(decision.kind, "split")
        self.assertEqual([s["department"] for s in decision.steps],
                         ["database_engineering", "technical_documentation"])
        self.assertIsNone(decision.steps[0]["depends_on"])
        self.assertEqual(decision.steps[1]["depends_on"], 0)

    def test_a_sentence_with_two_subjects_is_not_split(self):
        # mentions security and a database but asks for one thing: no split
        decision = self.brain.decide("راجع مخطط قاعدة البيانات من ناحية الأمان")
        self.assertNotEqual(decision.kind, "split")


class RefusalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.brain = CentralBrain()

    def test_request_without_evidence_is_refused_not_guessed(self):
        decision = self.brain.decide("ودي صورة من الأرقام اللي في ال prom بيطلع الصورة عاملة إزاي")
        self.assertEqual(decision.kind, "unrouted")
        self.assertEqual(decision.primary, "")
        self.assertEqual(decision.steps, [])

    def test_empty_request_is_refused(self):
        decision = self.brain.decide("   ")
        self.assertEqual(decision.kind, "unrouted")


class ClassifierDetailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = DepartmentRegistry()
        cls.classifier = Classifier(cls.registry)

    def test_two_spellings_of_one_word_do_not_double_count(self):
        scores, _ = self.classifier.score_text("الأداء وحش")
        self.assertEqual(scores["performance_engineering"], 3.5)

    def test_definite_article_still_matches_a_two_word_keyword(self):
        scores, _ = self.classifier.score_text("قاعدة البيانات بطيئة")
        self.assertGreaterEqual(scores["database_engineering"], 3.5)

    def test_scope_rule_is_reported_as_evidence(self):
        decision = Router(self.registry).route(
            "نريد بناء منظومة ذكاء اصطناعي هندسية متكاملة"
        )
        self.assertEqual(decision.primary, "software_architecture")
        terms = [e.term for e in decision.classification.evidence]
        self.assertIn("قاعدة نية: whole_system", terms)

    def test_normalization_removes_diacritics_and_unifies_letters(self):
        self.assertEqual(normalize("أَحْمَد"), "احمد")
        self.assertEqual(normalize("قاعدة"), "قاعده")


if __name__ == "__main__":
    unittest.main()
