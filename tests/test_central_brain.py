"""اختبارات العقل المركزي: التوجيه، تسجيل المهمة، ومن لم يُشغّل."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from brain.brain import CentralBrain


class CentralBrainTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.brain = CentralBrain(root=self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_routed_task_names_one_department_and_the_eleven_others(self):
        record = self.brain.handle(
            "اكتب لي كود C++ فيه دالة بتحسب مجموع الأرقام في مصفوفة", project="demo"
        )
        self.assertEqual(record["status"], "routed")
        self.assertEqual(record["departments_invoked"], ["programming"])
        self.assertEqual(len(record["departments_not_invoked"]), 11)
        self.assertNotIn("programming", record["departments_not_invoked"])
        self.assertFalse(record["delivery"]["executed"])

    def test_task_file_is_written_and_can_be_read_back(self):
        record = self.brain.handle(
            "صمم معمارية النظام وحدد الطبقات", project="demo"
        )
        path = Path(record["task_file"])
        self.assertTrue(path.exists(), "ملف المهمة لم يُكتب")
        saved = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(saved["task_id"], record["task_id"])
        self.assertEqual(saved["route"]["primary"], "software_architecture")
        reloaded = self.brain.load_task(record["task_id"], project="demo")
        self.assertEqual(reloaded["task_id"], record["task_id"])

    def test_refused_task_runs_no_department(self):
        record = self.brain.handle("ودي صورة من الأرقام اللي في ال prom", project="demo")
        self.assertEqual(record["status"], "refused")
        self.assertEqual(record["departments_invoked"], [])

    def test_two_requests_get_two_task_ids(self):
        first = self.brain.handle("اكتب كود C++", project="demo")
        second = self.brain.handle("صمم معمارية النظام", project="demo")
        self.assertNotEqual(first["task_id"], second["task_id"])
        self.assertEqual(len(self.brain.list_tasks(project="demo")), 2)


if __name__ == "__main__":
    unittest.main()
