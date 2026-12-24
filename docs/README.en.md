# ENGINEERING BRAIN 100K — code README (stages one and two)

This repository holds a working local implementation of the specification in `README.md`.
Stage one: project skeleton, central brain, specialised routing, operation log.
Stage two: department execution engine — unified department interface, runtime with task lifecycle,
programming manager, code agent, independent review agent, testing agent, hand-off package,
per-task workspace with a path guard, file versions before modification, return-to-department on
test failure. Only the programming department executes; the other eleven expose the interface and
refuse to run.

A real C++ task is compiled with g++ 11.4.0 and executed; the tester computes the expected value
itself and compares it with the program's stdout. No success is recorded without that run.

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
- `docs/التقرير-العربي.md` — the Arabic report: what was built, test output, what is not built.

## Known limits

- Classification is rule based, not semantic. An ambiguous request is refused rather than guessed.
- Only the programming department executes. The other eleven are interface-only and refuse to run.
- The code agent writes C++ from a fixed template for the sum-of-array request shape; the build, the
  run and the comparison are real, the natural-language understanding is not.
- Quality gates, knowledge base, project memory, permissions enforcement, versioning and the agent
  dispatch mode are not built yet.
