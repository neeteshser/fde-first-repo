# LangGraph notes (day 13)

## Workflow

![LangGraph workflow](workflow.svg)

Solid arrows always run. Dashed arrows are conditional edges, where a router picks the next step.

## How it works

intake splits the question into topics, retrieve searches each one, draft writes the answer, and validate checks it's grounded, complete and in the right format. All nodes share one state dict. The trace field adds each node's name, so I can see the path every question took.

Routing: if no chunks are found it goes to no_answer. If validation fails it goes back to draft (or to retrieve if topics are missing), with a max of 2 attempts.

Yesterday the LLM picked the path itself. Here I drew the path, so it's less flexible but predictable.

## What I found

- Groq's json_schema mode failed on some prompts, so I switched to function_calling.
- The validator was too picky at first, so I told it to fail only for real problems.
- It still missed a broken table in one sample.
- All real samples passed first try, so the retry only shows in the forced-fail demo.
