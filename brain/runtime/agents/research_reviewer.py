"""مراجعة مستقلة لتقرير البحث: كل نتيجة لها مصدر أو موسومة كاستنتاج."""
from __future__ import annotations

import json
import re

from .base import Agent, AgentContext, AgentOutcome

SECTIONS = ["## السؤال", "## المنهج", "## المصادر", "## النتائج", "## حدود الاستنتاجات", "## الثقة"]


class ResearchReviewerAgent(Agent):
    agent_id = "rnd.reviewer"
    role_ar = "مراجعة تقرير البحث"
    write_prefixes = ["artifacts/"]

    def run(self, ctx: AgentContext) -> AgentOutcome:
        author = ctx.params.get("author", "")
        path = ctx.params.get("path", "docs/research_report.md")
        if author == self.agent_id:
            return AgentOutcome(self.agent_id, False, "رفضت المراجعة: الكاتب والمراجع نفس الوكيل")
        if not ctx.workspace.exists(path):
            return AgentOutcome(self.agent_id, False, f"لا يوجد تقرير للمراجعة: {path}")
        text = ctx.workspace.read(path)
        blocking: list[str] = []

        for section in SECTIONS:
            if section not in text:
                blocking.append(f"القسم ناقص: {section}")

        method = text.split("## المنهج", 1)[-1].split("##", 1)[0]
        steps = [line for line in method.splitlines() if re.match(r"^\d+\.", line.strip())]
        if len(steps) < 3:
            blocking.append("المنهج أقل من ثلاث خطوات")

        results = text.split("## النتائج", 1)[-1].split("##", 1)[0]
        claim_lines = [l.strip() for l in results.splitlines() if l.strip().startswith("-")]
        unsourced = [l for l in claim_lines if "[SRC-" not in l and "استنتاج" not in l]
        if unsourced:
            blocking.append(f"{len(unsourced)} نتيجة بلا مصدر وليست موسومة كاستنتاج")

        limits = text.split("## حدود الاستنتاجات", 1)[-1].split("##", 1)[0]
        if len([l for l in limits.splitlines() if l.strip().startswith("-")]) < 2:
            blocking.append("حدود الاستنتاجات أقل من بندين")

        confidence = text.split("## الثقة", 1)[-1].strip()
        if not confidence:
            blocking.append("درجة الثقة غير مذكورة")

        verdict = {
            "agent_id": self.agent_id,
            "author": author,
            "independent": author != self.agent_id,
            "verdict": "approved" if not blocking else "rejected",
            "blocking": blocking,
            "claims_checked": len(claim_lines),
            "path": path,
        }
        ctx.workspace.write("artifacts/review.json", json.dumps(verdict, ensure_ascii=False, indent=2),
                            self.agent_id, self.write_prefixes)
        return AgentOutcome(self.agent_id, not blocking,
                            "المراجعة قبلت التقرير" if not blocking else "المراجعة رفضت: " + "؛ ".join(blocking),
                            data=verdict)
