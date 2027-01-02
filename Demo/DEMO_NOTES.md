# Day 29: Demo preparation

I got the CXone Implementation Assistant ready for a 9-minute demo: the problem, the solution, how it works, a live run, proof it works, the value, and its limits.

## What's in this folder

| File | What it's for |
|---|---|
| `DEMO_SCRIPT.md` | What I say and what I show, section by section, with timings |
| `ARCHITECTURE.md` | One request end to end, and why I built it this way |
| `CONTRIBUTIONS.md` | What I built, with links to the code and evidence |
| `METRICS.md` | Every number I quote, and where it comes from |
| `REHEARSAL.md` | Pre-demo checklist, timing log, expected questions |
| `CXone Implementation Assistant - demo.pdf` / `.html` | Offline copy of the deck (11 slides) |
| [Online deck](https://claude.ai/artifact/1w97oZNxuJQtab11Qarvdn) | The editable deck, with speaker notes |

I also added `Capstone/demo_check.py`. I run it 10 minutes before the demo. It checks the API, MCP, the knowledge base and the UI. It also runs the demo scenario, a follow-up and an injection, then prints GO or NO-GO.

## The live demo

1. I paste the Acme Bank requirement and show the extracted requirements, the steps with citations, the checklists and the risks.
2. I send a follow-up in the same session ("Also add a go-live plan…"). It comes back as turn 2 and adds a go-live step.
3. I paste an injection attempt, which is blocked before the model is called. Then I paste a requirement with a test card number and email, and the warning shows they were removed.

If something fails, I don't debug on stage. I switch to the recorded runs in `Capstone/DEMO_RESULTS.md` and `Validation/ACCEPTANCE_RESULTS.md`.

## Numbers I use

- 65 tests passing, lint clean, CI on every push
- 7/11 live acceptance scenarios pass, up from 5/11, including all 5 safety scenarios
- 0 invented citations
- 15.7 s median plan time over 17 live runs on the free tier
- 11 defects found, 8 fixed
- Cost of about $0.006 per plan. This is an estimate, and I say so.

## What rehearsal found

The first follow-up I planned ("add web chat") didn't change the plan at all. I looked into it and found a real bug. A follow-up's new need was never searched, because only the first 6 queries ran and only the top 8 sources were kept. So the new need was always listed as "not covered".

I fixed it in `graph.py`: a follow-up now searches the new text first and keeps those hits. I logged it as DEF-11 and re-tested it live, and all 65 tests still pass. I also switched the demo follow-up to go-live, because the knowledge base has no chat doc.

## Still to do

- Do at least two timed run-throughs out loud and fill in the log in `REHEARSAL.md`. I expect about 9–9½ minutes. If I run long, I'll trim the problem, challenges, value and limits sections.
- Restart the server on port 8010 before the demo so it runs the fixed code, then check that `demo_check.py` prints GO.
- Add the Servion logo and colours to the deck once I have them.
