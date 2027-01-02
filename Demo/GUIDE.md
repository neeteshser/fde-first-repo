# Day 29: Demo preparation for the CXone Implementation Assistant

An 8–10 minute demo: the problem, the solution, how it works, a live run, proof it works, the value, and its limits.

| Step | What | File |
|---|---|---|
| 1 | Business problem | `DEMO_SCRIPT.md` §1 |
| 2 | Solution overview | `DEMO_SCRIPT.md` §2 |
| 3 | Architecture walkthrough | `ARCHITECTURE.md` + `DEMO_SCRIPT.md` §3 |
| 4 | Live demo scenario + readiness check | `DEMO_SCRIPT.md` §4, `Capstone/demo_check.py` |
| 5 | Technical decisions and challenges | `DEMO_SCRIPT.md` §5 |
| 6 | Individual contributions with evidence | `CONTRIBUTIONS.md` |
| 7 | Quality, reliability, metrics | `METRICS.md` + `DEMO_SCRIPT.md` §6 |
| 8 | Business value | `DEMO_SCRIPT.md` §7 |
| 9 | Limitations and next steps | `DEMO_SCRIPT.md` §8 |
| 10 | Deck + full rehearsal with a timer | [slide deck](https://claude.ai/artifact/1w97oZNxuJQtab11Qarvdn), `REHEARSAL.md` |

## Timing (9 minutes, 1 minute spare)

| Time | Section |
|---|---|
| 0:00–1:00 | Problem and solution |
| 1:00–3:00 | Architecture |
| 3:00–6:00 | Live demo |
| 6:00–7:00 | Testing, security, reliability |
| 7:00–8:00 | My contributions |
| 8:00–9:00 | Value, limits, next steps |

## Rules I'm following

- Every number is measured (tests, live runs) or clearly labelled as an estimate.
- There's a backup for every live step: `Capstone/DEMO_RESULTS.md`, `Validation/ACCEPTANCE_RESULTS.md`.
- Run `python demo_check.py` 10 minutes before going on.
