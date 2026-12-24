"""قاعدة كل وكيل: هوية، صلاحيات مسارات، ونتيجة موثقة."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..workspace import TaskWorkspace


@dataclass
class AgentContext:
    task_id: str
    request: str
    workspace: TaskWorkspace
    language: str
    params: dict[str, Any] = field(default_factory=dict)
    contract: dict[str, Any] = field(default_factory=dict)
    feedback: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentOutcome:
    agent_id: str
    ok: bool
    detail: str
    data: dict[str, Any] = field(default_factory=dict)
    files: list[dict] = field(default_factory=list)
    evidence: dict[str, Any] = field(default_factory=dict)


class Agent:
    agent_id = "agent"
    role_ar = ""
    write_prefixes: list[str] = []

    def run(self, ctx: AgentContext) -> AgentOutcome:  # pragma: no cover - abstract
        raise NotImplementedError
