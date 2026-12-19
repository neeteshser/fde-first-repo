# CrewAI vs LangGraph notes (day 17)

## What I built

The same 3-role workflow, twice: crew_app.py (CrewAI) and graph_app.py (LangGraph). Both use the same model, the same PDF and the same keyword search (knowledge.py).

| Role | Job | Hands off |
|---|---|---|
| Requirement Analyst | request → spec (goal, requirements, constraints, research questions) | spec |
| Researcher | searches the PDF for each question | findings with page numbers |
| Reviewer | checks findings against the spec, writes recommendations and a verdict | final output |

## How each one does it

| | CrewAI | LangGraph |
|---|---|---|
| Roles | Agent(role, goal, backstory) + Task(description, expected_output) | node functions with their own prompts |
| Handoff | `Task(context=[earlier tasks])` pastes earlier outputs into the prompt | nodes write to a shared State; Spec and Review are Pydantic models |
| Tool use | the Researcher decides what and how often to search | my code calls search() once per question |
| Flow | Process.sequential, fixed order, no going back | edges plus a loop: reviewer → researcher when there are gaps (max 2 rounds) |
| Code | shorter, reads like a job description | longer, but every step is explicit |

## Results

**Groq (gpt-oss-20b), single runs on the online store request:**
- CrewAI: good spec. The Researcher searched 10 times even though the prompt said at most 3, and it repeated one query. The Reviewer said NEEDS WORK, honestly, because the guide doesn't cover metadata. About 18 LLM calls.
- On the next run the Researcher used up its 10 steps, CrewAI forced a final answer with tools off, the model still tried a tool, and Groq returned a 400 error. I fixed it by capping searches inside the tool (MAX_SEARCHES = 4).
- LangGraph: clean spec, exactly 3 searches, approved on the first pass, about 5 LLM calls. But it cited 【2】 instead of page numbers, and the Reviewer didn't catch that.

**llama3.2 (Ollama), compare.py on 2 requests (SAMPLE_RESULTS.md):**
- CrewAI: 0 searches on both requests. The Researcher never used its tool, made up facts (like "Google Cloud Search") and the Reviewer still approved.
- LangGraph request 1: the first research pass had 0 questions, the Reviewer sent it back, the loop did 2 searches, then it was approved. The loop saved it.
- LangGraph request 2: crashed, because llama3.2 returned nothing for the structured Spec.

I ran out of Groq requests before I could run compare.py on Groq, so I don't have a same-model side-by-side with both requests yet.

## Trade-offs

**CrewAI**
- Good: fast to write, easy to read, roles feel natural, the agent can find extra things to search for.
- Bad: the agent controls the loop, so prompt rules are only suggestions. Hard limits have to go in the tools. It's harder to see why it did something, there's no going back to an earlier step in a sequential crew, and it needs a strong model.

**LangGraph**
- Good: I control every step, it's predictable, it costs fewer calls, it has loops and retries, there's a trace of the path, and it works better with a small model.
- Bad: more code, I have to design the flow myself, and it's only as smart as the steps I write.

**Both:** a Reviewer agent can approve bad output (made-up facts, wrong citations). An LLM checking an LLM isn't enough on its own.

## Recommendation

For FDE work, where it has to behave the same way every time and be easy to debug, I'd use LangGraph. I'd use CrewAI for quick prototypes or open-ended research where it's fine for agents to choose their own steps, with a strong model and limits inside the tools.
