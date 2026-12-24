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


def cmd_run(args) -> int:
    from .runtime import DepartmentRuntime

    brain = CentralBrain()
    record = brain.handle(args.request, project=args.project)
    if record["status"] != "routed":
        print("لم يتم التنفيذ: " + record["delivery"]["summary_ar"])
        return 1
    runtime = DepartmentRuntime()
    record = runtime.run(record, params={"inject": args.inject, "language": args.language})
    if args.json:
        _print(record)
        return 0
    execution = record["execution"]
    print(f"رقم المهمة: {record['task_id']}")
    print(f"القسم: {record['route']['primary']}   قابل للتنفيذ: {execution['executable']}")
    print(f"الحالة النهائية: {record['state']} ({execution.get('final_state_ar', '')})")
    print(f"عدد المحاولات: {execution['attempts']}")
    for index, run_result in enumerate(execution["runs"], start=1):
        print(f"-- المحاولة {index}: {'ناجحة' if run_result['ok'] else 'فاشلة'}")
        for note in run_result["notes"]:
            print(f"   {note}")
        if run_result["errors"]:
            for error in run_result["errors"]:
                print(f"   خطأ: {error}")
    if record.get("handoff"):
        print("-- حزمة التسليم:")
        for item in record["handoff"]["files"]:
            print(f"   {item['path']}  {item['bytes']} بايت  sha256={item['sha256'][:12]}")
        tests = record["handoff"]["tests"]
        if tests.get("stdout") is not None:
            print(f"   الاختبار: {tests.get('verdict')} | stdout={tests.get('stdout')!r} | "
                  f"exit={tests.get('exit_code')}")
        elif tests.get("checks"):
            passed = sum(1 for check in tests["checks"] if check["ok"])
            print(f"   التحقق: {tests.get('verdict')} | {passed}/{len(tests['checks'])} فحصاً ناجحاً")
            for check in tests["checks"]:
                print(f"     - {check['name']}: {'نجح' if check['ok'] else 'فشل'} ({check.get('detail','')})")
        else:
            print(f"   التحقق: {tests.get('verdict')}")
        print(f"   ملف المهمة: {record['task_file']}")
    return 0


def cmd_knowledge(args) -> int:
    from .knowledge_engine import KnowledgeEngine

    engine = KnowledgeEngine(project=args.project)
    if args.kb_command == "collect":
        _print(engine.collect(args.url, published=args.published, license_hint=args.license or ""))
    elif args.kb_command == "search":
        _print(engine.search(args.query, limit=args.limit))
    elif args.kb_command == "verify":
        _print(engine.answer(args.claim, args.url, args.quote))
    elif args.kb_command == "sources":
        _print(engine.sources())
    elif args.kb_command == "log":
        _print(engine.request_log())
    elif args.kb_command == "corpus":
        from .knowledge_engine.corpus import check_and_record

        rows = check_and_record(engine)
        for row in rows:
            print(f"{row['specialty']:<12} indexed={row['indexed']} chunks={row.get('chunks', 0):<4} {row['url']}")
        print(f"المصادر المفهرسة: {sum(1 for r in rows if r['indexed'])} من {len(rows)}")
    elif args.kb_command == "eval":
        from .knowledge_engine.eval_set import load_set
        from .knowledge_engine.evaluator import evaluate

        items = load_set()
        if getattr(args, "half", "all") in ("dev", "test"):
            from .knowledge_engine.split import half

            items = half(items, args.half)
        report = evaluate(engine, items, run_name=args.run)
        if args.json:
            _print({k: v for k, v in report.items() if k != "per_item"})
        else:
            for key in ("answerable", "answerable_en", "answerable_ar"):
                block = report[key]
                print(f"{key:<15} عدد={block['count']:<4} P@3={block['precision_at_3']:.3f} "
                      f"R@5={block['recall_at_5']:.3f} MRR={block['mrr']:.3f} nDCG@5={block['ndcg_at_5']:.3f}")
            u = report["unanswerable"]
            print(f"أسئلة بلا جواب: {u['correct_refusals']}/{u['count']} رفض صحيح، "
                  f"نسبة الإيجاب الكاذب {u['false_positive_rate']:.3f}")
            t = report["traps"]
            print(f"أسئلة الفخ: {t['correct_source']}/{t['count']} مصدر صحيح ({t['accuracy']:.3f})")
            print(f"أقصى نصيب لمصدر واحد: {report['max_source_share']:.3f}")
            print(f"عدد الأسئلة الفاشلة: {len(report['failures'])}")
            for failure in report["failures"][:8]:
                print(f"  [{failure['id']}] {failure['question'][:70]} -> {failure['failure_reason']}")
    return 0


def cmd_contract(args) -> int:
    from .runtime import DepartmentRuntime

    runtime = DepartmentRuntime()
    _print(runtime.contract(args.department))
    return 0


def cmd_memory(args) -> int:
    from .runtime.memory import open_memory
    from .runtime import DepartmentRuntime

    runtime = DepartmentRuntime()
    memory = open_memory(runtime.projects_dir / args.project, args.department, args.department)
    records = memory.records()
    if args.json:
        _print(records)
        return 0
    print(f"ذاكرة {args.department}: {len(records)} سجل")
    for record in records[-10:]:
        print(f"  {record['ts']}  {record['kind']:<12} {record['text'][:90]}")
    return 0


def cmd_sources(args) -> int:
    from .runtime.sources import SourceRegistry, network_available

    registry = SourceRegistry()
    print(f"الشبكة متاحة الآن: {network_available()}")
    for entry in registry.entries:
        print(f"{entry['id']}  {entry['title']}  {entry['url']}")
    return 0


def cmd_consult(args) -> int:
    from .runtime import DepartmentRuntime

    runtime = DepartmentRuntime()
    try:
        answer = runtime.consult(args.source, args.target, args.question)
    except Exception as exc:
        print(f"مرفوض: {exc}")
        return 1
    _print(answer)
    return 0


def cmd_handoff(args) -> int:
    from .runtime import DepartmentRuntime

    runtime = DepartmentRuntime()
    _print(runtime.handoff(args.task_id, args.project))
    return 0


def cmd_departments(args) -> int:
    brain = CentralBrain()
    departments = brain.departments()
    if args.json:
        _print(departments)
        return 0
    from .runtime import DepartmentRuntime

    runtime = DepartmentRuntime()
    for dept in departments:
        executable = getattr(runtime.departments[dept["key"]], "executable", False)
        mark = "ينفّذ" if executable else "واجهة فقط"
        print(f"{dept['key']:<24} {dept['name_ar']:<28} {dept['manager']:<22} {mark}")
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

    p_run = sub.add_parser("run", help="يوجّه الطلب ثم ينفذه في القسم المسؤول")
    p_run.add_argument("request")
    p_run.add_argument("--project", default="default")
    p_run.add_argument("--inject", default="none",
                       choices=["none", "wrong_sum", "always_wrong", "fake_source", "no_sources_undeclared"],
                       help="حقن خطأ متعمد لإثبات أن الاختبار يفشل ويعيد المهمة")
    p_run.add_argument("--language", default=None, choices=[None, "cpp", "python"])
    p_run.add_argument("--json", action="store_true")
    p_run.set_defaults(func=cmd_run)

    p_handoff = sub.add_parser("handoff", help="يعرض حزمة تسليم مهمة")
    p_handoff.add_argument("task_id")
    p_handoff.add_argument("--project", default="default")
    p_handoff.set_defaults(func=cmd_handoff)

    p_contract = sub.add_parser("contract", help="يعرض عقد قسم: مسؤولياته ووكلاؤه وشروط نجاحه")
    p_contract.add_argument("department")
    p_contract.set_defaults(func=cmd_contract)

    p_memory = sub.add_parser("memory", help="يعرض ذاكرة قسم مستقلة")
    p_memory.add_argument("department")
    p_memory.add_argument("--project", default="default")
    p_memory.add_argument("--json", action="store_true")
    p_memory.set_defaults(func=cmd_memory)

    p_sources = sub.add_parser("sources", help="يعرض سجل المصادر وحالة الشبكة")
    p_sources.set_defaults(func=cmd_sources)

    p_consult = sub.add_parser("consult", help="استشارة محددة بين قسمين حسب العقود")
    p_consult.add_argument("source")
    p_consult.add_argument("target")
    p_consult.add_argument("question")
    p_consult.set_defaults(func=cmd_consult)

    p_kb = sub.add_parser("knowledge", help="محرك المعرفة: جمع واسترجاع وتحقق")
    kb_sub = p_kb.add_subparsers(dest="kb_command", required=True)

    kb_collect = kb_sub.add_parser("collect")
    kb_collect.add_argument("url")
    kb_collect.add_argument("--published", default=None)
    kb_collect.add_argument("--license", default=None)
    kb_collect.add_argument("--project", default="general")

    kb_search = kb_sub.add_parser("search")
    kb_search.add_argument("query")
    kb_search.add_argument("--limit", type=int, default=5)
    kb_search.add_argument("--project", default="general")

    kb_verify = kb_sub.add_parser("verify")
    kb_verify.add_argument("claim")
    kb_verify.add_argument("--url", required=True)
    kb_verify.add_argument("--quote", default=None)
    kb_verify.add_argument("--project", default="general")

    kb_sources = kb_sub.add_parser("sources")
    kb_sources.add_argument("--project", default="general")

    kb_log = kb_sub.add_parser("log")
    kb_log.add_argument("--project", default="general")

    kb_corpus = kb_sub.add_parser("corpus")
    kb_corpus.add_argument("--project", default="general")

    kb_eval = kb_sub.add_parser("eval")
    kb_eval.add_argument("--run", default="manual")
    kb_eval.add_argument("--json", action="store_true")
    kb_eval.add_argument("--project", default="general")
    kb_eval.add_argument("--half", choices=["all", "dev", "test"], default="all",
                        help="نصف التقييم: التطوير أو الاختبار (الافتراضي الكل)")

    p_kb.set_defaults(func=cmd_knowledge)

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
