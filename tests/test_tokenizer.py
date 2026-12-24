"""اختبارات التطبيع والتقطيع: عربي، إنجليزي، مختلط، أرقام، وترقيم في كل موضع.

الغرض منع رجوع الخطأ الذي جعل «SELECT؟» كلمة واحدة لا تطابق شيئاً.
"""
from __future__ import annotations

import unittest

from brain.knowledge_engine.retriever import _tokens


class PunctuationTests(unittest.TestCase):
    def test_arabic_question_mark_does_not_glue_to_latin_term(self):
        self.assertEqual(_tokens("إزاي أحدد عدد الصفوف من SELECT؟"),
                         ["إزاي", "أحدد", "عدد", "الصفوف", "من", "select"])

    def test_arabic_question_mark_does_not_glue_to_latin_acronym(self):
        self.assertEqual(_tokens("إيه وظيفة ETag؟"), ["إيه", "وظيفة", "etag"])

    def test_arabic_comma_and_semicolon(self):
        self.assertEqual(_tokens("الصفوف، الراجعة؛ الكلاس"),
                         ["الصفوف", "الراجعة", "الكلاس"])

    def test_arabic_punctuation_at_the_start(self):
        self.assertEqual(_tokens("؟unittest"), ["unittest"])

    def test_repeated_arabic_punctuation(self):
        self.assertEqual(_tokens("الكلاس؟؟!"), ["الكلاس"])

    def test_arabic_percent_and_separators(self):
        self.assertEqual(_tokens("٪٥٠ ٫ ٬ unittest"), ["unittest"])

    def test_english_punctuation_in_every_position(self):
        # الحرف المفرد يُسقط (len > 1)، فـ"don't" تعطي "don" فقط
        self.assertEqual(_tokens("(LIMIT), rows. test-case: don't"),
                         ["limit", "rows", "test", "case", "don"])

    def test_no_token_carries_punctuation(self):
        for question in ["إزاي أكتشف الاختبارات من سطر الأوامر في unittest؟",
                         "إيه الأخطاء اللي ممكن تطلع من صفحة WebGL سليمة؟",
                         "What does the 500 status class indicate?"]:
            for token in _tokens(question):
                self.assertFalse(any(ch in token for ch in "؟،؛٪.!?()[]{}:;,\"'"),
                                 f"token {token!r} carries punctuation")


class NormalisationTests(unittest.TestCase):
    def test_arabic_diacritics_stay_inside_the_word(self):
        tokens = _tokens("كَتَبَ")
        self.assertEqual(len(tokens), 1)
        self.assertIn("ك", tokens[0])

    def test_arabic_hamza_forms_are_kept_separate(self):
        self.assertEqual(_tokens("أحمد إبراهيم آدم"), ["أحمد", "إبراهيم", "آدم"])

    def test_english_case_is_lowered(self):
        self.assertEqual(_tokens("Unittest WEBGL Bm25"), ["unittest", "webgl", "bm25"])

    def test_mixed_word_keeps_both_scripts_apart(self):
        self.assertEqual(_tokens("unittestاختبار"), ["unittestاختبار"])
        self.assertEqual(_tokens("unittest اختبار"), ["unittest", "اختبار"])

    def test_bare_numbers_are_not_terms_today(self):
        # سلوك مقصود ومُعلن: الأرقام المجردة تُستبعد. تغييره تجربة مستقلة (V5).
        self.assertEqual(_tokens("500 status"), ["status"])
        self.assertEqual(_tokens("2024 report"), ["report"])

    def test_numbers_inside_words_survive(self):
        self.assertEqual(_tokens("bm25 http2 utf8"), ["bm25", "http2", "utf8"])

    def test_empty_and_none(self):
        self.assertEqual(_tokens(""), [])
        self.assertEqual(_tokens(None), [])

    def test_single_letters_are_dropped(self):
        self.assertEqual(_tokens("a I x test"), ["test"])


if __name__ == "__main__":
    unittest.main()
