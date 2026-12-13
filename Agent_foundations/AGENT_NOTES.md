# Agent notes (day 12)

## Agent loop

            User question (POST /ask)
                      │
                      ▼
       ┌──────────────────────────────┐
       │ LLM reads messages + tools   │◄─────────────┐
       │ (REASON)                     │              │
       └──────────────┬───────────────┘              │
                      │                              │
               Tool calls?                           │
             ┌────────┴────────┐                     │
            no                yes                    │
             │                 │                     │
             ▼                 ▼                     │
   ┌──────────────────┐   Which tool? (ACT)          │
   │ Final answer     │   ┌─────┴──────────┐         │
   │ + sources        │   ▼                ▼         │
   └──────────────────┘ parse_         search_       │
                        requirements   documents     │
                          │                │         │
                          ▼                ▼         │
                    goal, topics,    chunks with     │
                    format           page numbers    │
                          └───────┬────────┘         │
                                  ▼                  │
                   Add result to messages            │
                   + update state (OBSERVE)          │
                                  │                  │
                             step < 6? ── yes ───────┘
                                  │
                                 no
                                  ▼
                       Stop: step limit reached

## How it works

The agent has 2 tools. parse_requirements breaks a request into goal, topics, constraints and format. search_documents searches the same PDF as RAG_v1 and returns chunks with page numbers. The LLM (gpt-oss-20b on Groq) picks which tool to call based on the docstrings.

The loop is in agent.py. The LLM decides, my code runs the tool, and the result goes back into the messages. That repeats until the LLM stops asking for tools, with a max of 6 steps. Besides the messages I keep a small state dict with the parsed requirements, the searches made, the pages found and the step count.

I also put it behind a FastAPI endpoint (POST /ask). It returns the answer plus the state, and every question gets saved to SAMPLE_OUTPUTS.md.

## Workflow vs agent

RAG_v1 always does the same thing: search once, then answer. The agent picks its own path. In my samples, "hi" used no tools, a simple question used 1 search, and the table question did a parse plus 3 searches.

## What I found

- At first the agent skipped parse_requirements and did one big search. It only parsed once I changed the prompt to say ALWAYS, with a clear trigger (more than one question, or a format asked for).
- It answered "who won the 2022 World Cup" from its own knowledge without searching. The answer was right but not from the document. I added a rule that any factual question must be searched first, and now it says it's not in the document.
- The parser sometimes mixed up my instruction with the user's text (goal came back as "Extract the requirements from this request"). A clearer prompt and json_schema mode fixed it.
- The pages in state are everything retrieved, not just what the answer cites, so they don't always match.
- Each question starts fresh. Memory across questions would be the next thing to add.
