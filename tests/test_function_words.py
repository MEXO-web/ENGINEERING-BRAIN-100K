"""اختبارات قائمة الكلمات الوظيفية: لا كلمة معنى قابلة للاستبعاد، والنص لا يُعاد كتابته."""
from __future__ import annotations

import unittest

from brain.knowledge_engine import function_words as fw
from brain.knowledge_engine.engine import KnowledgeEngine


class GroupTests(unittest.TestCase):
    def test_protected_words_are_never_droppable(self):
        self.assertEqual(fw.DROPPABLE & fw.PROTECTED, frozenset())

    def test_negation_and_comparison_are_protected(self):
        for word in ["not", "no", "without", "except", "only", "before", "after",
                     "more", "than", "difference", "between", "single", "first"]:
            self.assertEqual(fw.classify(word), "logical", word)
            self.assertNotIn(word, fw.DROPPABLE)

    def test_technical_words_are_protected(self):
        for word in ["default", "value", "type", "mode"]:
            self.assertEqual(fw.classify(word), "technical", word)
            self.assertNotIn(word, fw.DROPPABLE)

    def test_low_value_group_is_droppable(self):
        for word in ["the", "of", "how", "what", "do"]:
            self.assertEqual(fw.classify(word), "low_value", word)
            self.assertIn(word, fw.DROPPABLE)

    def test_content_word_has_no_group(self):
        self.assertEqual(fw.classify("unittest"), "content")


class RetrieverPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = KnowledgeEngine()

    def test_question_text_is_not_rewritten(self):
        question = "How do you limit the number of rows returned by a SELECT?"
        before = self.engine.search(question, limit=5)
        self.engine.retriever.stop_match = fw.DROPPABLE
        try:
            after = self.engine.search(question, limit=5)
        finally:
            self.engine.retriever.stop_match = frozenset()
        self.assertEqual(before["query"], question)
        self.assertEqual(after["query"], question)

    def test_all_low_value_question_does_not_break_the_match(self):
        self.engine.retriever.stop_match = fw.DROPPABLE
        try:
            result = self.engine.search("what is the", limit=5)
        finally:
            self.engine.retriever.stop_match = frozenset()
        self.assertIn("results", result)
        self.assertIsInstance(result["results"], list)

    def test_proximity_policy_keeps_the_same_candidates(self):
        """القرب يغيّر الترتيب لا المطابقة: نفس المقاطع، ترتيب مختلف مسموح."""
        question = "How do you run a single test method from the command line?"
        default = self.engine.search(question, limit=5)
        self.engine.retriever.stop_proximity = fw.DROPPABLE
        try:
            prox = self.engine.search(question, limit=5)
        finally:
            self.engine.retriever.stop_proximity = frozenset()
        self.assertEqual({r["chunk_id"] for r in default["results"]},
                         {r["chunk_id"] for r in prox["results"]})
        self.assertTrue(all("مطابقة نصية" in r["reasons"][0] for r in prox["results"]))

if __name__ == "__main__":
    unittest.main()
