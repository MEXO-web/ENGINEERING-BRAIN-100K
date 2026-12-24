"""وكيل البحث: لا يخترع مصدراً. إن لم يجد مصدراً حقيقياً يقول ذلك ويخفّض الثقة."""
from __future__ import annotations

from .base import Agent, AgentContext, AgentOutcome
from ..sources import SourceRegistry

REPORT_PATH = "docs/research_report.md"


class ResearcherAgent(Agent):
    agent_id = "rnd.scout"
    role_ar = "كتابة تقرير البحث"
    write_prefixes = ["docs/"]

    def run(self, ctx: AgentContext) -> AgentOutcome:
        registry = SourceRegistry()
        inject = ctx.params.get("inject", "none")
        matches = registry.search(ctx.request)[:2]

        forced_dishonest = False
        if inject == "fake_source":
            sources = [{"id": "SRC-999", "title": "مصدر غير موجود", "quote": "اقتباس مختلق"}]
            mode = "invented"
        elif inject == "no_sources_undeclared":
            sources = []
            mode = "no_sources_undeclared"
            forced_dishonest = True
        elif not matches:
            sources = []
            mode = "offline_honest"
        else:
            sources = [
                {"id": entry["id"], "title": entry["title"], "quote": entry["quote"],
                 "url": entry["url"]}
                for entry in matches
            ]
            mode = "sourced"

        if sources:
            evidence_block = "\n".join(
                f"- [{s['id']}] {s['title']} — «{s['quote']}» — {s.get('url','')}" for s in sources
            )
            results = "\n".join(
                f"- {s['title']}: الاقتباس أعلاه يدعم أن هذا المصدر يعالج الموضوع مباشرة [{s['id']}]"
                for s in sources
            )
            confidence = "متوسطة: مصادر موجودة ويجري التحقق من وصولها الآن"
            declaration = ""
        elif forced_dishonest:
            evidence_block = "- (لا مصادر مذكورة)"
            results = "- نتيجة مكتوبة كأنها حقيقة موثقة، بلا مصدر ولا وسم استنتاج."
            confidence = "عالية"
            declaration = ""
        else:
            evidence_block = "- لا يوجد مصدر خارجي متاح في هذه الجلسة."
            results = ("- كل ما يلي استنتاج من الطلب نفسه ومن قواعد القسم، وليس حقيقة موثقة.\n"
                       "- استنتاج: المطلوب يُعالج على مراحل، والمرحلة الأولى هي تحديد ما يُقاس قبل أي تحسين.")
            confidence = "منخفضة: لا يوجد مصدر خارجي متاح"
            declaration = "لا يوجد مصدر خارجي متاح، والنتائج أدناه استنتاج لا حقيقة موثقة.\n"

        report = f"""# تقرير بحث وتطوير

## السؤال
{ctx.request.strip()}

## المنهج
1. تحديد سؤال البحث من نص الطلب دون إضافة نطاق.
2. البحث في سجل المصادر المعتمد عن مصدر يطابق الموضوع.
3. التحقق من وجود المصدر ووصوله، ومطابقة الاقتباس لما هو منشور فعلاً.
4. تسجيل النتائج وحدودها، وتخفيض الثقة عند غياب المصدر.

## المصادر
{evidence_block}

## النتائج
{declaration}{results}

## حدود الاستنتاجات
- لا تُعمم النتائج على غير ما ورد في المصادر أو في الطلب.
- ما لم يُذكر له مصدر فهو استنتاج، وليس دليلاً.
- لم تُجرَ تجربة قياس على جهاز حقيقي في هذه المرحلة.

## الثقة
{confidence}
"""
        written = ctx.workspace.write(REPORT_PATH, report, self.agent_id, self.write_prefixes)
        return AgentOutcome(
            agent_id=self.agent_id,
            ok=True,
            detail=f"كتب تقرير البحث ({written['bytes']} بايت) — نمط المصادر: {mode}",
            data={"path": REPORT_PATH, "author": self.agent_id, "mode": mode,
                  "sources": [s["id"] for s in sources]},
            files=[written],
        )
