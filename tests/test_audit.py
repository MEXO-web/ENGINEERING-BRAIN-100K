"""اختبارات سجل العمليات: كل خطوة تُكتب، والسجل يُقرأ ويفهم."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from brain.audit import AuditLog
from brain.brain import CentralBrain


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.brain = CentralBrain(root=self.root)
        self.audit_path = self.root / "logs" / "audit.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def test_every_stage_of_a_request_is_logged_in_order(self):
        record = self.brain.handle("اكتب لي كود C++ فيه دالة", project="demo")
        lines = self.audit_path.read_text(encoding="utf-8").strip().splitlines()
        entries = [json.loads(line) for line in lines]
        actions = [e["action"] for e in entries if e["detail"].get("task_id") == record["task_id"]]
        self.assertEqual(
            actions,
            ["request_received", "classification", "route_decision", "task_saved"],
        )
        for entry in entries:
            self.assertIn("ts", entry)
            self.assertIn("actor", entry)
            self.assertIn("outcome", entry)

    def test_refusal_is_logged_as_refused(self):
        record = self.brain.handle("ودي صورة من الأرقام اللي في ال prom", project="demo")
        entries = [
            json.loads(line)
            for line in self.audit_path.read_text(encoding="utf-8").strip().splitlines()
        ]
        outcomes = [
            e["outcome"] for e in entries
            if e["detail"].get("task_id") == record["task_id"]
        ]
        self.assertIn("refused", outcomes)

    def test_tail_returns_the_last_records(self):
        log = AuditLog(self.audit_path)
        for index in range(5):
            log.write("test.actor", f"step{index}", "ok", n=index)
        tail = log.tail(3)
        self.assertEqual([r["action"] for r in tail], ["step2", "step3", "step4"])


if __name__ == "__main__":
    unittest.main()
