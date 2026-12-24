"""اختبارات المجموعة الجديدة: مجمّدة، مودعة قبل التشغيل، ومقاسة مرة واحدة."""
from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

from brain.knowledge_engine import heldout_v2
from brain.knowledge_engine.heldout_v2 import load, write

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "eval_runs"


class HeldoutTests(unittest.TestCase):
    def test_set_is_frozen_and_matches_its_hash(self):
        rows = load()
        payload = "\n".join(json.dumps(r, ensure_ascii=False, sort_keys=True) for r in rows)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        self.assertEqual(digest, "5547c39cb242c0b5555bbcb3e83743489862ab9b6e2228af0239e97e06743c00")
        self.assertEqual(len(rows), 40)

    def test_set_has_all_four_kinds(self):
        types = {row["type"] for row in load()}
        self.assertEqual(types, {"answerable", "unanswerable", "trap"})
        langs = {row["lang"] for row in load()}
        self.assertEqual(langs, {"en", "ar"})

    def test_heldout_was_run_exactly_once(self):
        runs = sorted(p.name for p in RUNS.glob("stage7_heldout*.json"))
        self.assertEqual(runs, ["stage7_heldout_once.json"], f"تشغيلات المجموعة الجديدة: {runs}")

    def test_reported_counts_are_consistent(self):
        data = json.loads((RUNS / "stage7_heldout_once.json").read_text(encoding="utf-8"))
        en, ar, allq = data["answerable_en"], data["answerable_ar"], data["answerable"]
        self.assertEqual(en["count"] + ar["count"], allq["count"])
        successes = round(allq["success_rate"] * allq["count"])
        self.assertEqual(round(en["success_rate"] * en["count"]) +
                         round(ar["success_rate"] * ar["count"]), successes)

    def test_rebuild_is_deterministic(self):
        first = write()
        second = write()
        self.assertEqual(first["sha256"], second["sha256"])
        self.assertEqual(first["sha256"], heldout_v2.write()["sha256"])


if __name__ == "__main__":
    unittest.main()
