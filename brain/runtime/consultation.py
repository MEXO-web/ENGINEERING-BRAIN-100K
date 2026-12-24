"""الاستشارة بين الأقسام: سؤال محدد، جواب محدود، ومسؤولية لا تنتقل."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .contract import DepartmentContract
from .memory import open_memory


class ConsultationDenied(Exception):
    """استشارة غير مسموحة بعقد القسم."""


class ConsultationBroker:
    def __init__(self, contracts: dict[str, DepartmentContract], audit=None,
                 project_dir: Path | None = None):
        self.contracts = contracts
        self.audit = audit
        self.project_dir = Path(project_dir) if project_dir else None

    def consult(self, from_key: str, to_key: str, question: str, task_id: str = "") -> dict:
        if from_key not in self.contracts:
            raise ConsultationDenied(f"قسم غير معروف: {from_key}")
        if to_key not in self.contracts:
            raise ConsultationDenied(f"قسم غير معروف: {to_key}")
        source = self.contracts[from_key]
        if not source.may_consult(to_key):
            if self.audit:
                self.audit.write(from_key, "consultation", "denied", target=to_key, task_id=task_id)
            raise ConsultationDenied(
                f"{from_key} لا يملك صلاحية استشارة {to_key} "
                f"(المسموح: {list(source.consult_allowed)})"
            )
        target = self.contracts[to_key]
        answer = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "task_id": task_id,
            "from": from_key,
            "to": to_key,
            "question": question,
            "bounded_by": {
                "quality_standards": list(target.quality_standards),
                "failure_conditions": list(target.failure_conditions),
                "responsibilities": list(target.responsibilities),
            },
            "answer": (
                f"{to_key} يجيب على السؤال المحدد فقط: «{question}». "
                f"ما يطلبه من أي تنفيذ: {'؛ '.join(target.quality_standards)}. "
                f"وما يرفضه: {'؛ '.join(target.failure_conditions)}."
            ),
            "responsibility_note": f"المسؤولية تبقى على {from_key}؛ هذه استشارة لا تنفيذ.",
        }
        if self.project_dir is not None:
            memory = open_memory(self.project_dir, to_key, to_key)
            memory.add("consultation", f"استشارة من {from_key}: {question}", task_id=task_id,
                       refs={"from": from_key})
            artifacts = self.project_dir / "tasks" / task_id / "artifacts"
            artifacts.mkdir(parents=True, exist_ok=True)
            (artifacts / f"consultation_{from_key}__{to_key}.json").write_text(
                json.dumps(answer, ensure_ascii=False, indent=2), encoding="utf-8")
        if self.audit:
            self.audit.write(from_key, "consultation", "allowed", target=to_key, task_id=task_id)
        return answer
