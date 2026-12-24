"""اختبارات محرك تنفيذ الأقسام: ستة براهين كما حددها أحمد."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from brain.brain import CentralBrain
from brain.runtime import DepartmentRuntime
from brain.runtime.agents import AgentContext, ProgrammerAgent, ReviewerAgent
from brain.runtime.states import IllegalTransition, TaskState, transition
from brain.runtime.workspace import (
    OutsideWorkspaceError,
    PathNotAllowedForAgent,
    TaskWorkspace,
)

CPP_REQUEST = "اكتب لي كود C++ فيه دالة بتحسب مجموع الأرقام في مصفوفة وتطبع الناتج"


class RuntimeTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.brain = CentralBrain(root=self.root)
        self.runtime = DepartmentRuntime(root=self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def run_task(self, request: str = CPP_REQUEST, inject: str = "none") -> dict:
        record = self.brain.handle(request, project="demo")
        self.assertEqual(record["status"], "routed")
        return self.runtime.run(record, params={"inject": inject})


class ProgrammingAloneTests(RuntimeTestCase):
    """1) قسم البرمجة وحده ينفذ الطلب."""

    def test_only_programming_executes(self):
        record = self.run_task()
        self.assertEqual(record["route"]["primary"], "programming")
        self.assertEqual(record["departments_invoked"], ["programming"])
        self.assertEqual(record["execution"]["department"], "programming")
        self.assertTrue(record["execution"]["executable"])
        # no other department has any output in this project
        tasks_dir = self.root / "projects" / "demo" / "tasks" / record["task_id"]
        self.assertTrue(tasks_dir.exists())
        other_departments = [k for k in self.runtime.departments if k != "programming"]
        self.assertEqual(len(other_departments), 11)
        for key in other_departments:
            self.assertFalse((tasks_dir / "departments" / key).exists())
        self.assertEqual(record["state"], TaskState.READY_FOR_HANDOFF.value)


class IndependenceTests(RuntimeTestCase):
    """2) المراجعة مستقلة عن كاتب الكود."""

    def test_reviewer_refuses_to_review_its_own_code(self):
        workspace = TaskWorkspace(self.root / "projects" / "demo", "T-independent")
        ctx = AgentContext(
            task_id="T-independent",
            request=CPP_REQUEST,
            workspace=workspace,
            language="cpp",
            params={"author": "prog.reviewer", "path": "src/main.cpp"},
        )
        ProgrammerAgent().run(AgentContext(
            task_id="T-independent", request=CPP_REQUEST, workspace=workspace, language="cpp"))
        outcome = ReviewerAgent().run(ctx)
        self.assertFalse(outcome.ok)
        self.assertIn("نفس الوكيل", outcome.detail)

    def test_review_agent_differs_from_author_in_a_real_run(self):
        record = self.run_task()
        review = record["handoff"]["review"]
        self.assertEqual(review["agent_id"], "prog.reviewer")
        self.assertEqual(review["author"], "prog.coder")
        self.assertNotEqual(review["agent_id"], review["author"])
        self.assertTrue(review["independent"])
        self.assertEqual(review["verdict"], "approved")


class RepairTests(RuntimeTestCase):
    """3) فشل الاختبار يعيد المهمة للقسم."""

    def test_failed_test_returns_task_and_repair_succeeds(self):
        record = self.run_task(inject="wrong_sum")
        runs = record["execution"]["runs"]
        self.assertEqual(record["execution"]["attempts"], 2)
        self.assertFalse(runs[0]["ok"])
        self.assertEqual(runs[0]["tests"]["verdict"], "failed")
        self.assertNotEqual(runs[0]["tests"]["stdout"], str(runs[0]["tests"]["expected"]))
        self.assertTrue(runs[1]["ok"])
        self.assertEqual(runs[1]["tests"]["verdict"], "passed")
        self.assertEqual(record["state"], TaskState.READY_FOR_HANDOFF.value)
        states = [entry["to"] for entry in record["state_history"]]
        self.assertEqual(
            states,
            ["in_progress", "failed", "in_progress", "succeeded", "ready_for_handoff"],
        )

    def test_persistent_failure_ends_as_failed_without_handoff(self):
        record = self.run_task(inject="always_wrong")
        self.assertEqual(record["state"], TaskState.FAILED.value)
        self.assertEqual(record["execution"]["attempts"], 3)
        self.assertNotIn("handoff", record)
        handoff_path = (self.root / "projects" / "demo" / "tasks" / record["task_id"]
                        / "artifacts" / "handoff.json")
        self.assertFalse(handoff_path.exists())


class RealBuildTests(RuntimeTestCase):
    """4) النجاح ينتج ملفات قابلة للاستخدام، وبدليل بناء حقيقي."""

    def test_files_exist_and_test_report_is_real(self):
        record = self.run_task()
        task_dir = self.root / "projects" / "demo" / "tasks" / record["task_id"]
        source = task_dir / "src" / "main.cpp"
        binary = task_dir / "build" / "app"
        report = json.loads((task_dir / "artifacts" / "test_report.json").read_text(encoding="utf-8"))
        self.assertTrue(source.exists())
        self.assertGreater(source.stat().st_size, 100)
        self.assertTrue(binary.exists())
        self.assertGreater(binary.stat().st_size, 1000)
        self.assertIn("g++", report["compiler"])
        self.assertIn("-std=c++17", report["build_command"])
        self.assertEqual(report["build_exit"], 0)
        self.assertEqual(report["stdout"], str(report["expected"]))
        self.assertEqual(report["exit_code"], 0)
        self.assertEqual(report["verdict"], "passed")
        handoff = json.loads((task_dir / "artifacts" / "handoff.json").read_text(encoding="utf-8"))
        self.assertTrue(handoff["files"])
        for item in handoff["files"]:
            self.assertEqual(len(item["sha256"]), 64)

    def test_no_success_without_a_test_result(self):
        record = self.run_task()
        self.assertIn("tests", record["handoff"])
        self.assertEqual(record["handoff"]["tests"]["verdict"], "passed")
        self.assertNotEqual(record["handoff"]["tests"].get("stdout"), None)


class AuditOrderTests(RuntimeTestCase):
    """5) سجل العمليات يسجل كل مرحلة بالترتيب."""

    def test_audit_records_every_stage_in_order(self):
        record = self.run_task()
        log_path = self.root / "logs" / "audit.jsonl"
        entries = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines() if line]
        actions = [e["action"] for e in entries if e["detail"].get("task_id") == record["task_id"]]
        expected = [
            "request_received", "classification", "route_decision", "task_saved",
            "execution_start", "plan", "task_state",
            "attempt_start",
            "agent_start", "agent_end",          # coder
            "agent_start", "agent_end",          # reviewer
            "agent_start", "agent_end",          # tester
            "attempt_result",
            "task_state",                        # succeeded
            "task_state",                        # ready for hand-off
            "handoff_ready",
        ]
        self.assertEqual(actions, expected)
        state_notes = [e["detail"].get("note") for e in entries
                       if e["action"] == "task_state" and e["detail"].get("task_id") == record["task_id"]]
        self.assertEqual(state_notes, ["بدء التنفيذ في programming", "نجحت المحاولة 1",
                                       "حزمة التسليم جاهزة"])
        agents = [e["detail"].get("agent") for e in entries
                  if e["action"] == "agent_start" and e["detail"].get("task_id") == record["task_id"]]
        self.assertEqual(agents, ["prog.coder", "prog.reviewer", "prog.tester"])
        self.assertIn("handoff_ready", actions)


class PermissionTests(RuntimeTestCase):
    """6) القسم لا يعدّل ملفات خارج صلاحياته."""

    def test_workspace_rejects_paths_outside_the_task(self):
        workspace = TaskWorkspace(self.root / "projects" / "demo", "T-guard")
        for bad in ["../evil.txt", "../../evil.txt", "/tmp/evil.txt", "src/../../evil.txt"]:
            with self.assertRaises(OutsideWorkspaceError):
                workspace.resolve(bad)
        with self.assertRaises(OutsideWorkspaceError):
            workspace.write("../evil.txt", "x", "prog.coder", ["../"])
        self.assertFalse((self.root / "projects" / "demo" / "evil.txt").exists())

    def test_agent_cannot_write_outside_its_own_area(self):
        workspace = TaskWorkspace(self.root / "projects" / "demo", "T-guard2")
        with self.assertRaises(PathNotAllowedForAgent):
            workspace.write("tests/hijack.py", "x", "prog.coder", ["src/"])
        with self.assertRaises(PathNotAllowedForAgent):
            workspace.write("src/main.cpp", "x", "prog.reviewer", ["artifacts/"])
        self.assertFalse((workspace.root / "tests" / "hijack.py").exists())

    def test_state_machine_refuses_illegal_transition(self):
        record = {"state": TaskState.ROUTED.value, "state_history": []}
        with self.assertRaises(IllegalTransition):
            transition(record, TaskState.SUCCEEDED, "قفز غير مسموح")
        transition(record, TaskState.IN_PROGRESS, "بدء")
        self.assertEqual(record["state"], TaskState.IN_PROGRESS.value)


if __name__ == "__main__":
    unittest.main()
