"""Specialised routing: one responsible department, a split only when the request really has two tasks,
and a consultation when the responsible department needs another department's answer."""
from __future__ import annotations

import re

from .classifier import Classifier, normalize
from .config import routing_config
from .departments import DepartmentRegistry
from .models import RouteDecision

# Splitting on "و" is deliberately aggressive: a fragment only becomes a task if it starts with an
# imperative verb, so a sentence that merely mentions two subjects is not turned into two tasks.
CLAUSE_SPLIT = re.compile(r"\s+و|\s*،\s*|\s*؛\s*|\.\s+|\n+| ثم | وبعدها | وكمان | بعد كده ")


class Router:
    def __init__(self, registry: DepartmentRegistry, classifier: Classifier | None = None,
                 config: dict | None = None):
        self.registry = registry
        self.config = config or routing_config()
        self.classifier = classifier or Classifier(registry, self.config)
        self.split_verbs = [normalize(v) for v in self.config.get("split_verbs", [])]

    # ---------- pieces ----------

    def _clauses(self, text: str) -> list[str]:
        parts = [p.strip(" .،؛\n") for p in CLAUSE_SPLIT.split(text)]
        return [p for p in parts if len(p) >= 4]

    def _starts_with_verb(self, clause: str) -> bool:
        first = normalize(clause).split(" ")[0] if clause.strip() else ""
        return first in self.split_verbs

    def _split_steps(self, text: str) -> list[dict]:
        min_score = float(self.config.get("split_min_score", 3.0))
        steps: list[dict] = []
        for clause in self._clauses(text):
            if not self._starts_with_verb(clause):
                continue
            cls = self.classifier.classify(clause)
            if cls.score < min_score:
                continue
            existing = next((s for s in steps if s["department"] == cls.department), None)
            if existing is not None:
                existing["request"] += " | " + clause
                continue
            steps.append(
                {
                    "department": cls.department,
                    "request": clause,
                    "score": cls.score,
                    "depends_on": len(steps) - 1 if steps else None,
                    "why": [e.term for e in cls.evidence[:4]],
                }
            )
        max_steps = int(self.config.get("max_steps", 3))
        return steps[:max_steps]

    def _consultations(self, text: str, primary: str, classification) -> list[dict]:
        normalized = normalize(text)
        found: list[dict] = []
        phrases = [normalize(p) for p in self.config.get("consult_phrases", [])]
        explicit = any(p and p in normalized for p in phrases)

        for trigger in self.registry.get(primary).consult_triggers:
            term = normalize(trigger.get("term", ""))
            target = trigger.get("consult", "")
            if term and term in normalized and target and target != primary:
                found.append(
                    {
                        "department": target,
                        "reason": trigger.get("why", "استشارة محددة من القسم المسؤول"),
                        "trigger": trigger["term"],
                        "mode": "department_trigger",
                    }
                )

        if explicit and not found:
            for key, score in classification.ranked:
                if key != primary and score > 0:
                    found.append(
                        {
                            "department": key,
                            "reason": "الطلب يذكر استشارة صريحة، والدليل يشير لهذا القسم",
                            "trigger": "explicit_consultation",
                            "mode": "explicit",
                        }
                    )
                    break

        unique: list[dict] = []
        seen: set[str] = set()
        for item in found:
            if item["department"] in seen:
                continue
            seen.add(item["department"])
            unique.append(item)
        return unique

    # ---------- decision ----------

    def route(self, text: str) -> RouteDecision:
        classification = self.classifier.classify(text)
        min_primary = float(self.config.get("min_primary_score", 1.0))

        if not (text or "").strip() or classification.score < min_primary:
            return RouteDecision(
                kind="unrouted",
                primary="",
                rationale="لا يوجد دليل كافٍ في الطلب لتحديد قسم مسؤول؛ لن يتم تخمين قسم.",
                classification=classification,
            )

        steps = self._split_steps(text)
        consultations = self._consultations(text, classification.department, classification)

        if len(steps) >= 2:
            primary = steps[0]["department"]
            top_terms = "، ".join(e.term for e in classification.evidence[:3]) or "لا يوجد"
            rationale = (
                "الطلب فيه أكثر من مهمة مستقلة، وكل مهمة تبدأ بفعل وتشير لقسم مختلف: "
                + " ثم ".join(f"{s['department']} ({s['score']})" for s in steps)
                + f". القسم المسؤول عن المهمة الأولى: {primary}. أقوى دليل في الطلب: {top_terms}."
            )
            return RouteDecision(
                kind="split",
                primary=primary,
                rationale=rationale,
                classification=classification,
                steps=steps,
                consultations=consultations,
            )

        primary = classification.department
        top_terms = "، ".join(f"{e.term}({e.weight})" for e in classification.evidence[:4])
        step = {
            "department": primary,
            "request": text,
            "score": classification.score,
            "depends_on": None,
            "why": [e.term for e in classification.evidence[:4]],
        }
        if consultations:
            consult_names = "، ".join(c["department"] for c in consultations)
            rationale = (
                f"القسم المسؤول: {primary} بدليل {top_terms}. "
                f"ويحتاج استشارة محددة من {consult_names} بسبب: "
                + "؛ ".join(c["reason"] for c in consultations)
                + ". الاستشارة لا تنقل المسؤولية ولا تعني تشغيل قسم آخر على المهمة."
            )
            return RouteDecision(
                kind="consultation",
                primary=primary,
                rationale=rationale,
                classification=classification,
                steps=[step],
                consultations=consultations,
            )

        rationale = f"القسم المسؤول: {primary} بدليل {top_terms}. لا توجد مهمة ثانية ولا استشارة مطلوبة."
        return RouteDecision(
            kind="single",
            primary=primary,
            rationale=rationale,
            classification=classification,
            steps=[step],
        )
