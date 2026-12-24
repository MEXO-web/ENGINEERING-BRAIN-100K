"""وكيل الاختبار: يبني ويشغّل الكود فعلياً، ويحسب الناتج المتوقع بنفسه لا من الكود."""
from __future__ import annotations

import json
import re

from .base import Agent, AgentContext, AgentOutcome
from ..shell import run_command


def _compiler_version() -> str:
    out = run_command(["g++", "--version"], cwd=".", timeout=20)
    if out["returncode"] != 0:
        return ""
    return out["stdout"].splitlines()[0] if out["stdout"] else ""


def _extract_array(source: str) -> list[int]:
    """يقرأ مصفوفة الأرقام من الكود ليعرف الوكيل ما يجب أن يكون الناتج."""
    match = re.search(r"\{([-\d,\s]+)\}", source) or re.search(r"\[([-\d,\s]+)\]", source)
    if not match:
        return []
    return [int(part) for part in re.findall(r"-?\d+", match.group(1))]


class TesterAgent(Agent):
    agent_id = "prog.tester"
    role_ar = "اختبار الكود"
    write_prefixes = ["tests/", "build/", "artifacts/"]

    def run(self, ctx: AgentContext) -> AgentOutcome:
        path = ctx.params.get("path", "src/main.cpp" if ctx.language == "cpp" else "src/main.py")
        if not ctx.workspace.exists(path):
            return AgentOutcome(self.agent_id, False, f"لا يوجد ملف للاختبار: {path}")
        source = ctx.workspace.read(path)
        numbers = _extract_array(source)
        if not numbers:
            return AgentOutcome(self.agent_id, False, "لم أستطع قراءة مصفوفة الأرقام من الكود")
        expected = sum(numbers)  # يحسبها وكيل الاختبار بنفسه

        if ctx.language == "cpp":
            version = _compiler_version()
            if not version:
                report = {
                    "verdict": "failed",
                    "reason": "لا يوجد مترجم g++ في هذه البيئة: لم يُبنَ أي شيء ولم يُشغّل",
                    "compiler": "",
                }
                ctx.workspace.write("artifacts/test_report.json",
                                    json.dumps(report, ensure_ascii=False, indent=2),
                                    self.agent_id, self.write_prefixes)
                return AgentOutcome(self.agent_id, False, report["reason"], data=report)
            build = run_command(["g++", "-std=c++17", "-O2", "-o", "build/app", path],
                                cwd=ctx.workspace.root, timeout=120)
            if build["returncode"] != 0:
                report = {
                    "verdict": "failed",
                    "reason": "البناء فشل",
                    "compiler": version,
                    "build_command": build["command"],
                    "build_exit": build["returncode"],
                    "build_output": build["stderr"][-800:],
                }
                ctx.workspace.write("artifacts/test_report.json",
                                    json.dumps(report, ensure_ascii=False, indent=2),
                                    self.agent_id, self.write_prefixes)
                return AgentOutcome(self.agent_id, False, "البناء فشل: " + build["stderr"][-300:],
                                    data=report)
            run = run_command(["./build/app"], cwd=ctx.workspace.root, timeout=30)
            stdout = (run["stdout"] or "").strip()
            got = None
            if re.fullmatch(r"-?\d+", stdout.splitlines()[0] if stdout else ""):
                got = int(stdout.splitlines()[0])
            passed = run["returncode"] == 0 and got == expected
            report = {
                "verdict": "passed" if passed else "failed",
                "compiler": version,
                "build_command": build["command"],
                "build_exit": build["returncode"],
                "run_command": "./build/app",
                "stdout": stdout,
                "exit_code": run["returncode"],
                "expected": expected,
                "got": got,
                "numbers_read_from_source": numbers,
                "reason": "" if passed else "الناتج لا يساوي الناتج المتوقع",
            }
        else:
            run = run_command(["python3", path], cwd=ctx.workspace.root, timeout=30)
            stdout = (run["stdout"] or "").strip()
            got = int(stdout) if re.fullmatch(r"-?\d+", stdout or "") else None
            passed = run["returncode"] == 0 and got == expected
            report = {
                "verdict": "passed" if passed else "failed",
                "interpreter": "python3",
                "run_command": f"python3 {path}",
                "stdout": stdout,
                "exit_code": run["returncode"],
                "expected": expected,
                "got": got,
                "numbers_read_from_source": numbers,
                "reason": "" if passed else "الناتج لا يساوي الناتج المتوقع",
            }

        ctx.workspace.write("artifacts/test_report.json",
                            json.dumps(report, ensure_ascii=False, indent=2),
                            self.agent_id, self.write_prefixes)
        ctx.workspace.write("tests/test_contract.md",
                            "# عقد الاختبار\n\n"
                            f"- الملف المختبر: `{path}`\n"
                            f"- المصفوفة المقروءة من الكود: {numbers}\n"
                            f"- الناتج المتوقع (حسب وكيل الاختبار): {expected}\n"
                            f"- الناتج الفعلي: {report.get('got')}\n"
                            f"- الأمر: `{report.get('build_command', report.get('run_command'))}`\n"
                            f"- النتيجة: {report['verdict']}\n",
                            self.agent_id, self.write_prefixes)
        detail = (
            f"اختبار حقيقي: {report.get('compiler', 'python3')} | "
            f"{report.get('build_command', report.get('run_command'))} | "
            f"stdout={report.get('stdout')!r} | exit={report.get('exit_code')} | "
            f"المتوقع={expected} | النتيجة={report['verdict']}"
        )
        return AgentOutcome(self.agent_id, passed, detail, data=report, evidence=report)
