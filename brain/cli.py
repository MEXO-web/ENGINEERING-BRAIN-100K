"""Command line interface for the engineering brain."""
from __future__ import annotations

import argparse
import json
import sys

from .audit import AuditLog
from .brain import CentralBrain
from .config import AUDIT_FILE


def _print(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def cmd_route(args) -> int:
    brain = CentralBrain()
    decision = brain.decide(args.text)
    if args.json:
        _print(decision.to_dict())
        return 0
    print(f"نوع القرار: {decision.kind}")
    print(f"القسم المسؤول: {decision.primary or 'لا يوجد'}")
    print(f"السبب: {decision.rationale}")
    print("أعلى ثلاثة أقسام بالأدلة:")
    for key, score in decision.classification.ranked[:3]:
        print(f"  - {key}: {score}")
    if decision.consultations:
        for consult in decision.consultations:
            print(f"استشارة: {consult['department']} ({consult['reason']})")
    return 0


def cmd_submit(args) -> int:
    brain = CentralBrain()
    record = brain.handle(args.text, project=args.project)
    if args.json:
        _print(record)
        return 0
    print(f"رقم المهمة: {record['task_id']}")
    print(f"الحالة: {record['status']}")
    if record["status"] == "refused":
        print(record["delivery"]["summary_ar"])
        return 0
    print(f"نوع التوجيه: {record['route']['kind']}")
    print(f"القسم المسؤول: {record['route']['primary']}")
    print(f"السبب: {record['route']['rationale']}")
    print(f"أقسام شُغّلت: {', '.join(record['departments_invoked'])}")
    print(f"أقسام لم تُشغّل: {', '.join(record['departments_not_invoked'])}")
    print(f"ملف المهمة: {record['task_file']}")
    return 0


def cmd_tasks(args) -> int:
    brain = CentralBrain()
    tasks = brain.list_tasks(args.project)
    if args.json:
        _print(tasks)
        return 0
    if not tasks:
        print("لا توجد مهام محفوظة")
        return 0
    for task in tasks:
        print(f"{task['task_id']}  {task['status']:<8}  {', '.join(task['departments_invoked']):<24}  {task['request']}")
    return 0


def cmd_task(args) -> int:
    brain = CentralBrain()
    _print(brain.load_task(args.task_id, args.project))
    return 0


def cmd_departments(args) -> int:
    brain = CentralBrain()
    departments = brain.departments()
    if args.json:
        _print(departments)
        return 0
    for dept in departments:
        print(f"{dept['key']:<24} {dept['name_ar']:<28} {dept['manager']}")
    return 0


def cmd_audit(args) -> int:
    log = AuditLog(AUDIT_FILE)
    records = log.tail(args.tail)
    if args.json:
        _print(records)
        return 0
    for record in records:
        detail = json.dumps(record["detail"], ensure_ascii=False)
        print(f"{record['ts']}  {record['actor']:<14} {record['action']:<18} {record['outcome']:<8} {detail[:120]}")
    return 0


def cmd_demo(args) -> int:
    from .demo import run_demo

    return run_demo(json_output=args.json)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="brain",
        description="ENGINEERING BRAIN 100K - العقل المركزي والتوجيه المتخصص",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_route = sub.add_parser("route", help="يقرر القسم المسؤول بدون تنفيذ وبدون تسجيل مهمة")
    p_route.add_argument("text")
    p_route.add_argument("--json", action="store_true")
    p_route.set_defaults(func=cmd_route)

    p_submit = sub.add_parser("submit", help="يستقبل طلباً، يوجهه، ويسجل المهمة وسجل العمليات")
    p_submit.add_argument("text")
    p_submit.add_argument("--project", default="default")
    p_submit.add_argument("--json", action="store_true")
    p_submit.set_defaults(func=cmd_submit)

    p_tasks = sub.add_parser("tasks", help="يعرض المهام المحفوظة")
    p_tasks.add_argument("--project", default="default")
    p_tasks.add_argument("--json", action="store_true")
    p_tasks.set_defaults(func=cmd_tasks)

    p_task = sub.add_parser("task", help="يعرض مهمة واحدة كاملة")
    p_task.add_argument("task_id")
    p_task.add_argument("--project", default="default")
    p_task.set_defaults(func=cmd_task)

    p_dept = sub.add_parser("departments", help="يعرض الأقسام الاثني عشر")
    p_dept.add_argument("--json", action="store_true")
    p_dept.set_defaults(func=cmd_departments)

    p_audit = sub.add_parser("audit", help="آخر عمليات مسجلة")
    p_audit.add_argument("--tail", type=int, default=20)
    p_audit.add_argument("--json", action="store_true")
    p_audit.set_defaults(func=cmd_audit)

    p_demo = sub.add_parser("demo", help="عرض التوجيه على طلبات حقيقية")
    p_demo.add_argument("--json", action="store_true")
    p_demo.set_defaults(func=cmd_demo)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
