"""مراجعة مستقلة للخطة المعمارية."""
from __future__ import annotations

import json
import re

from .base import Agent, AgentContext, AgentOutcome

REQUIRED_SECTIONS = ["## السياق", "## القيود", "## الخيارات المدروسة", "## القرار",
                     "## المقايضات", "## المخاطر", "## ما لا يغطيه هذا القرار"]


class ArchReviewerAgent(Agent):
    agent_id = "arch.reviewer"
    role_ar = "مراجعة الخطة المعمارية"
    write_prefixes = ["artifacts/"]

    def run(self, ctx: AgentContext) -> AgentOutcome:
        author = ctx.params.get("author", "")
        path = ctx.params.get("path", "docs/architecture_plan.md")
        if author == self.agent_id:
            return AgentOutcome(self.agent_id, False, "رفضت المراجعة: الكاتب والمراجع نفس الوكيل")
        if not ctx.workspace.exists(path):
            return AgentOutcome(self.agent_id, False, f"لا توجد خطة للمراجعة: {path}")
        text = ctx.workspace.read(path)
        blocking: list[str] = []
        findings: list[str] = []

        for section in REQUIRED_SECTIONS:
            if section not in text:
                blocking.append(f"القسم ناقص: {section}")
        options = re.findall(r"### الخيار ([A-Z])", text)
        if len(options) < 2:
            blocking.append("أقل من خيارين مدروسين")
        for option in options:
            block = text.split(f"### الخيار {option}", 1)[1].split("###", 1)[0]
            if "المزايا" not in block or "العيوب" not in block:
                blocking.append(f"الخيار {option} بلا مزايا وعيوب")
        if not re.search(r"القرار:\s*الخيار\s+[A-Z]", text):
            blocking.append("القرار لا يسمّي خياراً")
        if "TODO" in text or "..." in text:
            blocking.append("الخطة تحتوي موضعاً غير مكتمل")
        tradeoffs = text.split("## المقايضات", 1)[-1].split("##", 1)[0]
        if len([l for l in tradeoffs.splitlines() if l.strip().startswith("-")]) < 2:
            blocking.append("المقايضات أقل من بندين")
        risks = text.split("## المخاطر", 1)[-1].split("##", 1)[0]
        if len([l for l in risks.splitlines() if l.strip() and l.strip()[0].isdigit()]) < 2:
            blocking.append("المخاطر أقل من بندين")
        if len(text) < 600:
            findings.append("الخطة قصيرة")

        verdict = {
            "agent_id": self.agent_id,
            "author": author,
            "independent": author != self.agent_id,
            "verdict": "approved" if not blocking else "rejected",
            "blocking": blocking,
            "findings": findings,
            "options_found": options,
            "path": path,
        }
        ctx.workspace.write("artifacts/review.json", json.dumps(verdict, ensure_ascii=False, indent=2),
                            self.agent_id, self.write_prefixes)
        return AgentOutcome(self.agent_id, not blocking,
                            "المراجعة قبلت الخطة" if not blocking else "المراجعة رفضت: " + "؛ ".join(blocking),
                            data=verdict)
