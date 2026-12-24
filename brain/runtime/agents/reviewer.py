"""وكيل المراجعة: مستقل عن الكاتب، ولا يراجع كوده، ويصرّح بكل ملاحظة."""
from __future__ import annotations

import re

from .base import Agent, AgentContext, AgentOutcome
from ..shell import run_command

BLOCKED_PATTERNS = ["system(", "gets(", "strcpy(", "TODO", "FIXME"]


class ReviewerAgent(Agent):
    agent_id = "prog.reviewer"
    role_ar = "مراجعة الكود"
    write_prefixes = ["artifacts/"]

    def run(self, ctx: AgentContext) -> AgentOutcome:
        author = ctx.params.get("author", "")
        if author == self.agent_id:
            return AgentOutcome(
                agent_id=self.agent_id,
                ok=False,
                detail="رفضت المراجعة: الكاتب والمراجع نفس الوكيل",
                evidence={"author": author, "reviewer": self.agent_id},
            )
        path = ctx.params.get("path", "src/main.cpp" if ctx.language == "cpp" else "src/main.py")
        if not ctx.workspace.exists(path):
            return AgentOutcome(self.agent_id, False, f"لا يوجد ملف للمراجعة: {path}")

        source = ctx.workspace.read(path)
        findings: list[str] = []
        blocking: list[str] = []

        for pattern in BLOCKED_PATTERNS:
            if pattern in source:
                blocking.append(f"نمط ممنوع في الكود: {pattern}")
        if ctx.language == "cpp":
            if "#include <iostream>" not in source:
                blocking.append("لا يوجد تضمين iostream")
            if "int main(" not in source:
                blocking.append("لا توجد دالة main")
            if not re.search(r"\bint\s+sum\s*\(", source):
                blocking.append("لا توجد دالة sum مستقلة عن main")
            if "std::cout" not in source:
                blocking.append("لا يوجد إخراج عبر std::cout")
            compile_check = run_command(
                ["g++", "-std=c++17", "-Wall", "-Wextra", "-Werror", "-fsyntax-only", path],
                cwd=ctx.workspace.root, timeout=60,
            )
            if compile_check["returncode"] != 0:
                blocking.append("الترجمة مع -Wall -Wextra -Werror فشلت")
            evidence = {
                "syntax_command": "g++ -std=c++17 -Wall -Wextra -Werror -fsyntax-only " + path,
                "syntax_exit": compile_check["returncode"],
                "syntax_output": (compile_check["stderr"] or compile_check["stdout"])[-600:],
            }
        else:
            compile_check = run_command(["python3", "-m", "py_compile", path],
                                        cwd=ctx.workspace.root, timeout=60)
            if compile_check["returncode"] != 0:
                blocking.append("الملف لا يُترجم في بايثون")
            if "def main(" not in source:
                blocking.append("لا توجد دالة main")
            evidence = {"syntax_command": "python3 -m py_compile " + path,
                        "syntax_exit": compile_check["returncode"]}

        if len(source.splitlines()) > 200:
            findings.append("الملف أطول من 200 سطر")
        ok = not blocking
        verdict = {
            "agent_id": self.agent_id,
            "author": author,
            "independent": author != self.agent_id,
            "verdict": "approved" if ok else "rejected",
            "blocking": blocking,
            "findings": findings,
            "evidence": evidence,
            "path": path,
        }
        import json
        ctx.workspace.write("artifacts/review.json", json.dumps(verdict, ensure_ascii=False, indent=2),
                            self.agent_id, self.write_prefixes)
        return AgentOutcome(
            agent_id=self.agent_id,
            ok=ok,
            detail="المراجعة قبلت الكود" if ok else "المراجعة رفضت: " + "؛ ".join(blocking),
            data=verdict,
            evidence=evidence,
        )
