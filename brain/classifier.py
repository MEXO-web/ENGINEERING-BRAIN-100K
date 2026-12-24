"""Turns a request into a department classification, with the evidence shown."""
from __future__ import annotations

import re
import unicodedata

from .departments import DepartmentRegistry
from .models import Classification, Evidence

ARABIC_DIACRITICS = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0670\u06D6-\u06ED]")
TATWEEL = "\u0640"

_NORMALIZE_MAP = {
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ى": "ي", "ئ": "ي", "ؤ": "و", "ة": "ه",
}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    text = ARABIC_DIACRITICS.sub("", text)
    text = text.replace(TATWEEL, "")
    for src, dst in _NORMALIZE_MAP.items():
        text = text.replace(src, dst)
    text = text.replace("\u200f", "").replace("\u200e", "")
    text = re.sub(r"[ \t]+", " ", text)
    return text.lower().strip()


def _term_pattern(term: str) -> re.Pattern:
    """Latin terms match on word boundaries; Arabic terms match as substrings.

    Arabic keywords of more than one word allow the definite article on each word, so
    "قاعدة بيانات" also matches "قاعدة البيانات".
    """
    if re.fullmatch(r"[a-z0-9 _\-]+", term):
        return re.compile(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])")
    words = [w for w in term.split(" ") if w]
    if len(words) == 1:
        return re.compile(re.escape(term))
    body = r"\s+".join(r"(?:ال)?" + re.escape(w) for w in words)
    return re.compile(body)


class Classifier:
    def __init__(self, registry: DepartmentRegistry, config: dict | None = None):
        self.registry = registry
        self.config = config or {}
        self._patterns: dict[str, list[tuple[str, float, re.Pattern]]] = {}
        for spec in registry.all():
            # two spellings that normalize to the same word (أمان / امان) must not count twice
            merged: dict[str, float] = {}
            for term, weight in spec.keywords.items():
                key = normalize(term)
                if not key:
                    continue
                merged[key] = max(merged.get(key, 0.0), float(weight))
            self._patterns[spec.key] = [
                (term, weight, _term_pattern(term)) for term, weight in merged.items()
            ]
        self._intent_rules = []
        for rule in self.config.get("intent_rules", []):
            self._intent_rules.append(
                {
                    "id": rule["id"],
                    "department": rule["department"],
                    "why": rule.get("why", ""),
                    "phrases": [normalize(p) for p in rule.get("phrases", [])],
                }
            )

    def score_text(self, text: str) -> tuple[dict[str, float], dict[str, list[Evidence]]]:
        normalized = normalize(text)
        scores: dict[str, float] = {}
        evidence: dict[str, list[Evidence]] = {}
        for key, patterns in self._patterns.items():
            total = 0.0
            found: list[Evidence] = []
            for term, weight, pattern in patterns:
                if not term:
                    continue
                match = pattern.search(normalized)
                if match:
                    total += weight
                    found.append(
                        Evidence(
                            department=key,
                            term=term,
                            weight=weight,
                            snippet=normalized[max(0, match.start() - 20): match.end() + 20],
                        )
                    )
            scores[key] = round(total, 3)
            evidence[key] = found
        return scores, evidence

    def _intent_rule(self, normalized: str) -> dict | None:
        for rule in self._intent_rules:
            for phrase in rule["phrases"]:
                if phrase and phrase in normalized:
                    return {**rule, "phrase": phrase}
        return None

    def classify(self, text: str) -> Classification:
        normalized = normalize(text)
        scores, evidence = self.score_text(text)
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        rule = self._intent_rule(normalized)
        if rule is not None:
            # an explicit scope rule outranks word counts; it is reported as evidence, never hidden
            department = rule["department"]
            ranked = sorted(scores.items(), key=lambda kv: (kv[0] != department, -kv[1], kv[0]))
            top_evidence = [
                Evidence(department=department, term=f"قاعدة نية: {rule['id']}", weight=99.0,
                         snippet=rule["why"])
            ] + sorted(evidence[department], key=lambda e: -e.weight)
            return Classification(
                department=department,
                score=scores.get(department, 0.0),
                ranked=ranked,
                evidence=top_evidence,
                normalized_text=normalized,
            )
        top_key, top_score = ranked[0]
        top_evidence = sorted(evidence[top_key], key=lambda e: -e.weight)
        return Classification(
            department=top_key,
            score=top_score,
            ranked=ranked,
            evidence=top_evidence,
            normalized_text=normalized,
        )
