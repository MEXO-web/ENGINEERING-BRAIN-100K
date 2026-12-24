"""اختبارات المرحلة الثالثة: المحرك الموحد، والمعمارية، والبحث، والذاكرة، والاستشارة."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from brain.brain import CentralBrain
from brain.runtime import DepartmentRuntime
from brain.runtime.consultation import ConsultationBroker, ConsultationDenied
from brain.runtime.engine import ExecutionEngine
from brain.runtime.interface import InterfaceOnlyDepartment
from brain.runtime.memory import DepartmentMemoryError, open_memory
from brain.runtime.sources import SourceRegistry, network_available

ARCH_REQUEST = "صمم معمارية النظام وحدد الطبقات والاعتماديات بين الوحدات"
RND_REQUEST = "اعمل بحث وتجربة على تقنية جديدة للرندر ونشوف تنفع ولا لأ"


class Stage3Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.brain = CentralBrain(root=self.root)
        self.runtime = DepartmentRuntime(root=self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def run_task(self, request: str, inject: str = "none") -> dict:
        record = self.brain.handle(request, project="demo")
        self.assertEqual(record["status"], "routed", record.get("delivery"))
        return self.runtime.run(record, params={"inject": inject})


class EngineTests(Stage3Base):
    def test_the_cycle_is_shared_not_owned_by_programming(self):
        for key in ("programming", "software_architecture", "research_development"):
            department = self.runtime.departments[key]
            self.assertIsInstance(department.engine, ExecutionEngine, key)
            self.assertTrue(department.executable, key)

    def test_only_three_departments_execute(self):
        executable = sorted(k for k, d in self.runtime.departments.items() if d.executable)
        self.assertEqual(executable, ["programming", "research_development", "software_architecture"])
        others = [k for k, d in self.runtime.departments.items() if not d.executable]
        self.assertEqual(len(others), 9)
        for key in others:
            self.assertIsInstance(self.runtime.departments[key], InterfaceOnlyDepartment)

    def test_every_published_contract_is_complete(self):
        contracts = self.runtime.contracts()
        self.assertEqual(len(contracts), 12, "العقد يجب أن يكون منشوراً لكل الأقسام")
        self.assertIn("programming", contracts)
        for key, contract in contracts.items():
            self.assertEqual(contract.problems(), [], key)
            self.assertTrue(contract.success_conditions and contract.failure_conditions)
            self.assertTrue(contract.memory_scope.startswith("departments/"))

    def test_interface_only_department_refuses_to_execute(self):
        department = self.runtime.departments["networking"]
        with self.assertRaises(NotImplementedError):
            department.execute(None)


class ArchitectureDepartmentTests(Stage3Base):
    def test_architecture_request_produces_a_reviewed_plan(self):
        record = self.run_task(ARCH_REQUEST)
        self.assertEqual(record["route"]["primary"], "software_architecture")
        self.assertEqual(record["departments_invoked"], ["software_architecture"])
        self.assertEqual(record["state"], "ready_for_handoff")
        task_dir = self.root / "projects" / "demo" / "tasks" / record["task_id"]
        plan = (task_dir / "docs" / "architecture_plan.md").read_text(encoding="utf-8")
        for section in ["## السياق", "## القيود", "## الخيارات المدروسة", "## القرار",
                        "## المقايضات", "## المخاطر", "## ما لا يغطيه هذا القرار"]:
            self.assertIn(section, plan)
        review = json.loads((task_dir / "artifacts" / "review.json").read_text(encoding="utf-8"))
        self.assertEqual(review["agent_id"], "arch.reviewer")
        self.assertEqual(review["author"], "arch.designer")
        self.assertTrue(review["independent"])
        self.assertEqual(review["verdict"], "approved")
        verification = json.loads((task_dir / "artifacts" / "verification.json").read_text(encoding="utf-8"))
        self.assertEqual(verification["verdict"], "passed")
        self.assertTrue(all(c["ok"] for c in verification["checks"]))
        self.assertGreaterEqual(len(verification["checks"]), 5)
        # programming must not have run
        self.assertFalse((task_dir / "src" / "main.cpp").exists())
        self.assertFalse((task_dir / "build" / "app").exists())

    def test_architecture_review_failure_returns_the_task(self):
        # خطة بلا بدائل: نحقن خطأ في وكيل التصميم ثم نتأكد أن المراجعة ترفض
        from brain.runtime.agents.base import AgentContext
        from brain.runtime.agents.arch_reviewer import ArchReviewerAgent
        from brain.runtime.workspace import TaskWorkspace

        workspace = TaskWorkspace(self.root / "projects" / "demo", "T-arch-bad")
        workspace.write("docs/architecture_plan.md", "# خطة\n## السياق\nقصير\n", "arch.designer", ["docs/"])
        ctx = AgentContext(task_id="T-arch-bad", request=ARCH_REQUEST, workspace=workspace,
                           language="ar", params={"author": "arch.designer",
                                                  "path": "docs/architecture_plan.md"})
        outcome = ArchReviewerAgent().run(ctx)
        self.assertFalse(outcome.ok)
        self.assertIn("القسم ناقص", outcome.detail)


class ResearchDepartmentTests(Stage3Base):
    def test_sourced_research_is_verified_live(self):
        if not network_available():
            self.skipTest("لا توجد شبكة: مسار المصادر لا يمكن التحقق منه الآن")
        record = self.run_task(RND_REQUEST)
        self.assertEqual(record["route"]["primary"], "research_development")
        self.assertEqual(record["state"], "ready_for_handoff")
        task_dir = self.root / "projects" / "demo" / "tasks" / record["task_id"]
        report = (task_dir / "docs" / "research_report.md").read_text(encoding="utf-8")
        for section in ["## السؤال", "## المنهج", "## المصادر", "## النتائج",
                        "## حدود الاستنتاجات", "## الثقة"]:
            self.assertIn(section, report)
        verification = json.loads((task_dir / "artifacts" / "verification.json").read_text(encoding="utf-8"))
        self.assertEqual(verification["verdict"], "passed")
        self.assertTrue(verification["network_available"])
        source_checks = [c for c in verification["checks"] if c["name"].startswith("المصدر")]
        self.assertTrue(source_checks)
        for check in source_checks:
            self.assertTrue(check["ok"])
            self.assertIn("http=200", check["detail"])
            self.assertIn("quote_found=True", check["detail"])

    def test_invented_source_is_refused(self):
        record = self.run_task(RND_REQUEST, inject="fake_source")
        self.assertEqual(record["state"], "failed")
        self.assertNotIn("handoff", record)
        task_dir = self.root / "projects" / "demo" / "tasks" / record["task_id"]
        verification = json.loads((task_dir / "artifacts" / "verification.json").read_text(encoding="utf-8"))
        self.assertEqual(verification["verdict"], "failed")
        self.assertIn("SRC-999", json.dumps(verification, ensure_ascii=False))

    def test_unsourced_and_undeclared_report_is_refused(self):
        record = self.run_task(RND_REQUEST, inject="no_sources_undeclared")
        self.assertEqual(record["state"], "failed")

    def test_offline_report_must_declare_no_source_and_low_confidence(self):
        # بتقرير بلا مصادر ولا إعلان: مرفوض
        from brain.runtime.agents.base import AgentContext
        from brain.runtime.agents.research_verifier import ResearchVerifierAgent
        from brain.runtime.workspace import TaskWorkspace

        workspace = TaskWorkspace(self.root / "projects" / "demo", "T-rnd-1")
        workspace.write("docs/research_report.md",
                        "# تقرير\n## السؤال\nس\n## المنهج\n1. أ\n2. ب\n3. ج\n## المصادر\n- لا شيء\n"
                        "## النتائج\n- نتيجة بلا مصدر\n## حدود الاستنتاجات\n- ح\n- ح\n## الثقة\nعالية\n",
                        "rnd.scout", ["docs/"])
        ctx = AgentContext(task_id="T-rnd-1", request=RND_REQUEST, workspace=workspace,
                           language="ar", params={"author": "rnd.scout",
                                                  "path": "docs/research_report.md"})
        outcome = ResearchVerifierAgent().run(ctx)
        self.assertFalse(outcome.ok)

        # وبإعلان صريح وثقة منخفضة: مقبول
        workspace.write("docs/research_report.md",
                        "# تقرير\n## السؤال\nس\n## المنهج\n1. أ\n2. ب\n3. ج\n## المصادر\n"
                        "- لا يوجد مصدر خارجي متاح في هذه الجلسة.\n## النتائج\n"
                        "- استنتاج: ما يلي استنتاج لا حقيقة.\n## حدود الاستنتاجات\n- ح\n- ح\n"
                        "## الثقة\nمنخفضة: لا يوجد مصدر خارجي متاح\n",
                        "rnd.scout", ["docs/"])
        outcome = ResearchVerifierAgent().run(ctx)
        self.assertTrue(outcome.ok, outcome.detail)


class MemoryIsolationTests(Stage3Base):
    def test_department_cannot_open_another_departments_memory(self):
        with self.assertRaises(DepartmentMemoryError):
            open_memory(self.root / "projects" / "demo", "programming", "software_architecture")
        with self.assertRaises(DepartmentMemoryError):
            open_memory(self.root / "projects" / "demo", "research_development", "programming")

    def test_memories_are_separate_files_and_do_not_leak(self):
        project = self.root / "projects" / "demo"
        programming = open_memory(project, "programming", "programming")
        research = open_memory(project, "research_development", "research_development")
        programming.add("decision", "قرار خاص بالبرمجة", task_id="T-1")
        research.add("decision", "قرار خاص بالبحث", task_id="T-2")
        self.assertNotEqual(programming.path, research.path)
        programming_text = programming.path.read_text(encoding="utf-8")
        research_text = research.path.read_text(encoding="utf-8")
        self.assertIn("قرار خاص بالبرمجة", programming_text)
        self.assertNotIn("قرار خاص بالبحث", programming_text)
        self.assertIn("قرار خاص بالبحث", research_text)
        self.assertNotIn("قرار خاص بالبرمجة", research_text)

    def test_a_real_run_writes_only_its_own_memory(self):
        self.run_task(ARCH_REQUEST)
        departments = self.root / "projects" / "demo" / "departments"
        arch_memory = departments / "software_architecture" / "memory.jsonl"
        self.assertTrue(arch_memory.exists())
        self.assertIn("software_architecture", arch_memory.read_text(encoding="utf-8"))
        self.assertFalse((departments / "programming" / "memory.jsonl").exists())


class ConsultationTests(Stage3Base):
    def test_allowed_consultation_is_bounded_and_does_not_transfer_work(self):
        answer = self.runtime.consult("programming", "cybersecurity",
                                      "هل يجوز تخزين كلمة المرور كنص صريح؟", task_id="T-consult")
        self.assertEqual(answer["to"], "cybersecurity")
        self.assertIn("quality_standards", answer["bounded_by"])
        self.assertIn("المسؤولية تبقى", answer["responsibility_note"])
        memory = open_memory(self.root / "projects", "cybersecurity", "cybersecurity")
        records = [r for r in memory.records() if r["kind"] == "consultation"]
        self.assertEqual(len(records), 1)

    def test_forbidden_consultation_is_denied(self):
        with self.assertRaises(ConsultationDenied):
            self.runtime.consult("software_architecture", "research_development", "ابحث لي عن تقنية")
        with self.assertRaises(ConsultationDenied):
            self.runtime.consult("programming", "game_development", "سؤال غير مسموح")

    def test_consultation_is_logged(self):
        self.runtime.consult("programming", "performance_engineering", "ما حد القبول للزمن؟",
                             task_id="T-consult-2")
        entries = [json.loads(l) for l in
                   (self.root / "logs" / "audit.jsonl").read_text(encoding="utf-8").splitlines() if l]
        consultations = [e for e in entries if e["action"] == "consultation"]
        self.assertTrue(any(e["outcome"] == "allowed" for e in consultations))


if __name__ == "__main__":
    unittest.main()
