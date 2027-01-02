# Rehearsal

## Before every run-through (and 10 minutes before the real demo)

- [ ] Server restarted on the latest code: `cd Capstone && source .venv/bin/activate && uvicorn api:app --port 8010`
- [ ] `python demo_check.py` prints **GO**
- [ ] Browser open at http://localhost:8010, deck open on slide 1
- [ ] Notes file with the 4 texts to paste (bank requirement, go-live follow-up, injection, card + email)
- [ ] Backup tabs open: `Capstone/DEMO_RESULTS.md`, `Validation/ACCEPTANCE_RESULTS.md`
- [ ] Notifications off, font size up in the browser

## Timing log (target 9:00, hard stop 10:00)

| Run | Problem + solution (1:00) | Architecture (2:00) | Live demo (3:00) | Challenges + quality (1:00) | Contributions (1:00) | Value + limits (1:00) | Total | What to fix |
|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | | | |
| 2 | | | | | | | | |
| 3 | | | | | | | | |

## What I check in the live part

- Plan status is `complete`, and I can click a citation.
- The follow-up is turn 2 **and actually adds a go-live step**. If it doesn't, I say it's the known gap (DEF-08) I cover in limitations.
- The injection is blocked, and the card and email show in the warning as removed.

## Questions I expect

| Question | My short answer |
|---|---|
| Why not one big prompt? | Small steps are testable, and code validation can't be talked out of its rule. |
| What if the LLM makes up a source? | Validation rejects any citation that isn't a retrieved doc; 0 invented in testing. |
| What if injection gets past the filter? | The LLM has no tools, and MCP is read-only, so the worst case is a bad plan. |
| How much does it cost? | About $0.006 of LLM per plan, my estimate, not measured in production. |
| How much time does it save? | Not measured yet; that's what the pilot is for. |
| Why 7/11 and not 11/11? | The 4 failures are quality (a missed need, weak grounding), not crashes; both are in my next steps. |
| What did the AI assistant do vs you? | It paired with me; I typed, ran, debugged and tested every part, and made the design choices. |
