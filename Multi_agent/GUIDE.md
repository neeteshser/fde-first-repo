# Day 17 – Multi-agent: CrewAI vs LangGraph

Same 3 roles, built twice:

| Role | Job | Hands off |
|---|---|---|
| Requirement Analyst | request → spec (goal, requirements, constraints, research questions) | spec |
| Researcher | searches the PDF for each research question | findings with page numbers |
| Reviewer | checks findings vs spec, writes final recommendations + verdict | final output |

## How each framework does it

| | CrewAI | LangGraph |
|---|---|---|
| Building block | `Agent(role, goal, backstory)` + `Task` | node functions + shared `State` |
| Handoff | `Task(context=[previous_task])` | nodes write to state, next node reads it |
| Tool use | agent **decides** when to call `search_documents` | **I** call `search()` in the researcher node |
| Flow | `Process.sequential` (fixed order) | edges, plus a loop: reviewer → researcher if gaps |

## Setup notes

- CrewAI needs Python 3.10+, so this folder has its own `.venv` (3.12).
- CrewAI talks to Groq through Groq's OpenAI-compatible URL (no extra package).
- Groq's free tier is 100 requests a day. One CrewAI run is about 10 calls and one LangGraph run about 5–7.
  `USE_OLLAMA = True` in `config.py` switches both to local llama3.2.

## Steps

| Step | File | What |
|---|---|---|
| 1 | terminal | venv + install |
| 2 | `config.py`, `knowledge.py` | shared LLM switch + PDF search |
| 3 | `crew_app.py` | CrewAI version |
| 4 | `graph_app.py` | LangGraph version |
| 5 | `compare.py` | run both on the same requests → `SAMPLE_RESULTS.md` |
| 6 | `COMPARISON_NOTES.md` | trade-offs + recommendation |
