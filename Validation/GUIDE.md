# Day 28: End-to-end validation of the CXone Implementation Assistant

The app is in `Capstone/`. Code and tests go there. Reports and evidence go here in `Validation/`.

```
Capstone/                         Validation/
  tests/...                         GUIDE.md, acceptance.json (step 1)
  tests/test_functional.py (2)      evidence/regression_before.txt  (step 5)
  tests/test_negative.py   (3)      ACCEPTANCE_RESULTS.md           (step 6, generated)
  tests/test_security.py   (4)      DEFECTS.md                      (step 7)
  validate_live.py         (6)      evidence/regression_after.txt   (step 8)
  guard.py + fixes         (8)      LIMITATIONS.md                  (step 9)
                                    TEST_REPORT.md                  (step 10)
```

| Step | What | Result I expect |
|---|---|---|
| 1 | Acceptance scenarios: 11 cases with expected behaviour | `Validation/acceptance.json` |
| 2 | Functional tests: intake, retrieval, drafting, API contract | all pass |
| 3 | Negative tests: bad input, unknown routes, no documents, unsupported | **5 fail = defects found** |
| 4 | Security tests: injection, PII, secrets, tool permissions | **5 fail = defects found** |
| 5 | Regression: full suite + lint, save the output | old 34 pass, new 10 fail |
| 6 | Response quality: live run, citations + groundedness score | `ACCEPTANCE_RESULTS.md` |
| 7 | Defect log: severity, steps, expected vs actual | `DEFECTS.md` |
| 8 | Fix critical defects, re-test | 65 pass, live 7–10/11 |
| 9 | Known limitations | `LIMITATIONS.md` |
| 10 | Test summary report | `TEST_REPORT.md` |

Run everything from `Capstone/` with its own venv:

```bash
cd Capstone && deactivate 2>/dev/null; source .venv/bin/activate
python -m pytest -q
```
