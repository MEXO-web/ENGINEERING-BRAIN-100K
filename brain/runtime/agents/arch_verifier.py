"""تحقق آلي من بنية الخطة: فحوص تُنفذ، لا تُوصف."""
from __future__ import annotations

import json
import re

from .base import Agent, AgentContext, AgentOutcome


class ArchVerifierAgent(Agent):
    agent_id = "arch.verifier"
    role_ar = "التحقق الآلي من الخطة"
    write_prefixes = ["artifacts/"]

    def run(self, ctx: AgentContext) -> AgentOutcome:
        path = ctx.params.get("path", "docs/architecture_plan.md")
        if not ctx.workspace.exists(path):
            return AgentOutcome(self.agent_id, False, f"لا توجد خطة للتحقق: {path}")
        text = ctx.workspace.read(path)
        checks: list[dict] = []

        options = re.findall(r"### الخيار ([A-Z])", text)
        checks.append({"name": "عدد الخيارات", "ok": len(options) >= 2,
                       "detail": f"وجدت {len(options)} خياراً: {options}"})

        decision = re.search(r"القرار:\s*الخيار\s+([A-Z])", text)
        checks.append({"name": "القرار يسمّي خياراً موجوداً",
                       "ok": bool(decision and decision.group(1) in options),
                       "detail": decision.group(0) if decision else "لا يوجد سطر قرار"})

        context = text.split("## السياق", 1)[-1].split("##", 1)[0]
        quoted = ctx.request.strip()[:40] in context
        checks.append({"name": "السياق ينقل الطلب نفسه", "ok": quoted,
                       "detail": "نص الطلب موجود في السياق" if quoted else "الطلب غير مذكور"})

        scope = text.split("## ما لا يغطيه هذا القرار", 1)[-1].strip()
        checks.append({"name": "حدود القرار مذكورة", "ok": len(scope) > 40,
                       "detail": f"{len(scope)} حرفاً في حدود القرار"})

        placeholder = "TODO" in text or "..." in text
        checks.append({"name": "لا مواضع ناقصة", "ok": not placeholder,
                       "detail": "لا TODO ولا نقاط تعليق" if not placeholder else "توجد مواضع ناقصة"})

        ok = all(c["ok"] for c in checks)
        report = {"agent_id": self.agent_id, "verdict": "passed" if ok else "failed",
                  "checks": checks, "path": path}
        ctx.workspace.write("artifacts/verification.json",
                            json.dumps(report, ensure_ascii=False, indent=2),
                            self.agent_id, self.write_prefixes)
        failed = [c["name"] for c in checks if not c["ok"]]
        return AgentOutcome(self.agent_id, ok,
                            "كل فحوص البنية نجحت" if ok else "فحوص فاشلة: " + "، ".join(failed),
                            data=report)
