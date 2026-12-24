# ENGINEERING BRAIN 100K — code README (stages one to seven)

This repository holds a working local implementation of the specification in `README.md`.
Stage one: project skeleton, central brain, specialised routing, operation log.
Stage two: department execution engine — unified department interface, runtime with task lifecycle,
programming manager, code agent, independent review agent, testing agent, hand-off package,
per-task workspace with a path guard, file versions before modification, return-to-department on
test failure. Only the programming department executes; the other eleven expose the interface and
refuse to run.

A real C++ task is compiled with g++ 11.4.0 and executed; the tester computes the expected value
itself and compares it with the program's stdout. No success is recorded without that run.

Stage three: the execution cycle is a shared engine (`brain/runtime/engine.py`); every department
publishes a contract (responsibilities, task types, permitted agents, inputs, outputs, tools,
quality standards, success and failure conditions, memory scope, consultation limits). Software
Architecture and Research & Development execute through the same engine. Each department has its own
memory that other departments cannot open. Consultations are bounded by contract. The research
department verifies every cited source live (fetch, HTTP status, quote present) and refuses invented
ones; with no source it must declare "no external source available" and low confidence.

Requirements: Python 3.10+, standard library only. No network access is used.

## Run

```bash
python3 -m brain departments
python3 -m brain route "اكتب لي كود C++ فيه دالة بتحسب مجموع الأرقام"
python3 -m brain submit "..." --project demo
python3 -m brain tasks --project demo
python3 -m brain audit --tail 20
python3 -m brain demo
python3 -m brain run "اكتب لي كود C++ فيه دالة بتحسب مجموع الأرقام في مصفوفة" --project demo
python3 -m brain run "..." --project demo --inject wrong_sum     # proves the repair loop
python3 -m brain run "..." --project demo --inject always_wrong  # proves failure ends as failed
python3 -m brain handoff <task_id> --project demo
python3 -m brain contract software_architecture
python3 -m brain memory software_architecture --project demo
python3 -m brain sources
python3 -m brain consult programming cybersecurity "هل يجوز تخزين كلمة المرور كنص صريح؟"
python3 -m brain knowledge collect https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices --published 2026-10-31
python3 -m brain knowledge search "WebGL errors"
python3 -m brain knowledge verify "<claim>" --url <url> --quote "<quote>"
python3 -m brain knowledge log
python3 -m brain knowledge corpus          # collect the licence-checked corpus
python3 -m brain knowledge eval --run name # measure and store a run in eval_runs/
python3 -m unittest discover -s tests -t . -v
```

## Layout

- `brain/brain.py` — central brain: receive, classify, route, persist, deliver.
- `brain/router.py` — routing: one department, split, consultation, refusal.
- `brain/classifier.py` — weighted keyword scoring plus explicit intent rules.
- `brain/audit.py` — append-only JSONL operation log.
- `brain/departments/*.json` — the twelve department specifications.
- `brain/config/*.json` — routing thresholds, split verbs, intent rules, agent permissions.
- `tests/` — routing acceptance tests, central brain tests, audit tests.
- `brain/runtime/` — execution engine: interface, runtime, states, workspace, handoff, manager, agents.
- `brain/knowledge_engine/` — fetch (robots, rate limit, cache), chunk, BM25 retrieval with reasons,
  evidence verification, confidence report, SQLite store with access log.
- `docs/التقرير-العربي.md` — the Arabic report: what was built, test output, what is not built.

## Known limits

- Classification is rule based, not semantic. An ambiguous request is refused rather than guessed.
- Programming, software architecture and research & development execute. The other nine are
  interface-only, publish a contract, and refuse to run.
- Research searches a curated two-entry source registry, not the open web.
- The architecture plan and the research report are generated from fixed templates; the reviews and
  the machine checks on them are real, the analysis is not.
- The code agent writes C++ from a fixed template for the sum-of-array request shape; the build, the
  run and the comparison are real, the natural-language understanding is not.
- Quality gates, knowledge base, project memory, permissions enforcement, versioning and the agent
  dispatch mode are not built yet.
