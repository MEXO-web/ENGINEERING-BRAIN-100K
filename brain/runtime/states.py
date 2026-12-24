"""حالات المهمة منفصلة، وكل انتقال مسموح مكتوب هنا."""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum


class TaskState(str, Enum):
    ROUTED = "routed"
    IN_PROGRESS = "in_progress"
    FAILED = "failed"
    SUCCEEDED = "succeeded"
    READY_FOR_HANDOFF = "ready_for_handoff"


ALLOWED = {
    TaskState.ROUTED: {TaskState.IN_PROGRESS},
    TaskState.IN_PROGRESS: {TaskState.FAILED, TaskState.SUCCEEDED},
    TaskState.FAILED: {TaskState.IN_PROGRESS},
    TaskState.SUCCEEDED: {TaskState.READY_FOR_HANDOFF},
    TaskState.READY_FOR_HANDOFF: set(),
}

ARABIC = {
    TaskState.ROUTED: "موجّهة",
    TaskState.IN_PROGRESS: "قيد التنفيذ",
    TaskState.FAILED: "فاشلة",
    TaskState.SUCCEEDED: "ناجحة",
    TaskState.READY_FOR_HANDOFF: "جاهزة للتسليم",
}


class IllegalTransition(Exception):
    pass


def transition(record: dict, new_state: TaskState, note: str = "") -> dict:
    current = TaskState(record["state"])
    if new_state not in ALLOWED[current]:
        raise IllegalTransition(f"{current.value} -> {new_state.value} غير مسموح")
    record["state"] = new_state.value
    record.setdefault("state_history", []).append(
        {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "from": current.value,
            "to": new_state.value,
            "note": note,
        }
    )
    return record
