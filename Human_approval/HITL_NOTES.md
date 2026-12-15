# Human approval notes (day 14)

## Workflow

![Human approval workflow](hitl.svg)

Same graph as day 13, but nothing gets accepted until a person says yes at human_review.

## How the pause works

human_review calls `interrupt()` with the draft and any validator issues. The graph stops there and the checkpointer (`InMemorySaver`) saves the state under a `thread_id`. To carry on, I call `app.invoke(Command(resume={"action": ..., "feedback": ...}), config)` with the same thread_id, and whatever I send becomes the return value of `interrupt()`.

On resume the node runs again from its first line, so I kept everything before `interrupt()` free of LLM calls.

## Approval rules

- approve: finalize, status approved
- changes: the feedback goes into the next draft prompt, then back for review
- reject with a reason: same as changes, so it regenerates
- reject with no reason: stop, status rejected
- typo like "maybe": ask again
- after 3 review rounds: stop, status rejected

## Errors

draft wraps the LLM call in try/except. If it fails, handle_error sends it back to draft, and after 2 errors it ends at failed instead of crashing. I tested this with a fake error switch, and once for real when Groq hit its 100 requests/day limit. That run ended cleanly at failed.

## What I found

- All 7 sample runs took the right path (SAMPLE_RUNS.md).
- I switched to local llama3.2 for the samples because of the Groq limit. It's slower, about 1.5 min a run.
- llama3.2 ignored "keep it to 3 steps" and "one line only" and added a testing step that's not in the doc. The validator didn't catch it. That's the whole point of the human check.
- The validator is advice now. Some drafts got approved with validate(fail), because the human decides.
- InMemorySaver loses paused runs if the script stops. A real app would need a database checkpointer.
