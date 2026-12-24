"""تحقق فعلي من المصادر: موجود في السجل، ويُفتح الآن، والاقتباس موجود في الصفحة."""
from __future__ import annotations

import json
import re

from .base import Agent, AgentContext, AgentOutcome
from ..sources import SourceRegistry, network_available

OFFLINE_DECLARATION = "لا يوجد مصدر خارجي متاح"


class ResearchVerifierAgent(Agent):
    agent_id = "rnd.verifier"
    role_ar = "التحقق من المصادر"
    write_prefixes = ["artifacts/"]

    def run(self, ctx: AgentContext) -> AgentOutcome:
        path = ctx.params.get("path", "docs/research_report.md")
        if not ctx.workspace.exists(path):
            return AgentOutcome(self.agent_id, False, f"لا يوجد تقرير للتحقق: {path}")
        text = ctx.workspace.read(path)
        registry = SourceRegistry()
        cited = sorted(set(re.findall(r"\[(SRC-\d+)\]", text)))
        checks: list[dict] = []
        online = network_available()

        if not cited:
            declared = OFFLINE_DECLARATION in text
            low_confidence = "منخفضة" in text.split("## الثقة", 1)[-1]
            checks.append({"name": "إعلان غياب المصدر", "ok": declared,
                           "detail": "التقرير يعلن صراحة عدم توفر مصدر خارجي" if declared
                           else "لا مصادر ولا إعلان: مرفوض"})
            checks.append({"name": "ثقة منخفضة معلنة", "ok": low_confidence,
                           "detail": "الثقة منخفضة ومعلنة" if low_confidence else "الثقة غير مخفضة"})
        else:
            for source_id in cited:
                entry = registry.get(source_id)
                if entry is None:
                    checks.append({"name": f"المصدر {source_id}", "ok": False,
                                   "detail": "غير موجود في سجل المصادر: مصدر مختلق"})
                    continue
                verification = registry.verify(source_id, entry["quote"])
                ok = bool(verification["retrievable"] and verification["quote_found"])
                checks.append({
                    "name": f"المصدر {source_id}",
                    "ok": ok,
                    "detail": f"http={verification.get('http_status')} "
                              f"quote_found={verification.get('quote_found')} "
                              f"{verification.get('reason', '')}".strip(),
                    "url": entry["url"],
                })
            if not online:
                checks.append({"name": "الشبكة", "ok": False,
                               "detail": "لا توجد شبكة الآن: لا يمكن تأكيد المصادر"})

        ok = all(c["ok"] for c in checks)
        report = {
            "agent_id": self.agent_id,
            "verdict": "passed" if ok else "failed",
            "network_available": online,
            "cited_sources": cited,
            "checks": checks,
            "path": path,
        }
        ctx.workspace.write("artifacts/verification.json",
                            json.dumps(report, ensure_ascii=False, indent=2),
                            self.agent_id, self.write_prefixes)
        failed = [c["name"] for c in checks if not c["ok"]]
        return AgentOutcome(self.agent_id, ok,
                            "كل المصادر تحققت فعلياً" if ok else "تحقق فاشل: " + "، ".join(failed),
                            data=report)
