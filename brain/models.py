"""Core data structures shared by every part of the system."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class DepartmentSpec:
    key: str
    name_ar: str
    name_en: str
    mandate: str
    manager: dict[str, Any]
    agents: list[dict[str, Any]]
    tools_policy: dict[str, Any]
    quality_standard: dict[str, Any]
    keywords: dict[str, float]
    consult_triggers: list[dict[str, Any]] = field(default_factory=list)
    concrete_worker: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Evidence:
    department: str
    term: str
    weight: float
    snippet: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Classification:
    department: str
    score: float
    ranked: list[tuple[str, float]]
    evidence: list[Evidence]
    normalized_text: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "department": self.department,
            "score": round(self.score, 3),
            "ranked": [
                {"department": d, "score": round(s, 3)} for d, s in self.ranked
            ],
            "evidence": [e.to_dict() for e in self.evidence],
        }


@dataclass
class RouteDecision:
    kind: str
    primary: str
    rationale: str
    classification: Classification
    steps: list[dict[str, Any]] = field(default_factory=list)
    consultations: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "primary": self.primary,
            "rationale": self.rationale,
            "classification": self.classification.to_dict(),
            "steps": self.steps,
            "consultations": self.consultations,
        }


@dataclass
class Change:
    """A proposed file change produced by a department worker."""

    path: str
    content: str
    kind: str = "code"
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "kind": self.kind,
            "note": self.note,
            "bytes": len(self.content.encode("utf-8")),
        }


@dataclass
class GateResult:
    name: str
    applicable: bool
    passed: bool
    detail: str
    evidence: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
