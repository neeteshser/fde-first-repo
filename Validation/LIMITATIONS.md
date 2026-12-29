# Known limitations and improvements

What the assistant can't do yet, or does unreliably. Where it makes sense, each item says what I'd do next.

## Answer quality (open defects)

| Limitation | Seen in | What I'd do |
|---|---|---|
| The drafter sometimes skips a need the docs do cover, and lists it as "not covered" instead (DEF-08). On a follow-up it can also drop a step from the earlier plan. | AC-02, AC-04 | Add a coverage check to validate: every spec feature must map to a step, or to a "not covered" risk whose topic isn't in the retrieved sources. Redraft if not. |
| About one step per plan is weakly grounded (under 0.3) or wasn't asked for (DEF-09). | AC-01, AC-05, AC-09 | Feed weak steps back to the drafter as problems. Try a stronger model than gpt-oss-20b. |
| Results change between runs. The same fixed code scored 10/11 in one live run and 7/11 in another. | live runs | Run the live suite 3 times and report the average. Keep temperature 0. |
| The groundedness score is word overlap, not meaning. A step can reuse the source's words and still be wrong. | design | Add a small LLM-as-judge check on a sample, reviewed by a person. |
| The `customer` field is accepted but ignored (DEF-10). | code review | Either use it in the plan title and history, or remove it from the contract. |

## Security

- **The injection filter is a word list.** It catches common phrasings. AC-08 shows the prompt rule is the second layer, but a clever attacker could still get past both. Nothing dangerous can happen, though, because the LLM has no tools: the graph calls MCP itself, and both tools are read-only. The worst case is a silly plan.
- **Redaction is pattern-based.** It removes card numbers (Luhn-checked), emails and phone numbers. It misses names, addresses, account numbers and IBANs. Long digit strings such as a 13-digit order number may be removed as phone numbers. That's the safe direction to get wrong.
- **There's no authentication.** Anyone who can reach the API can use it, and anyone who has a `session_id` can read that session.
- **Only basic rate limiting.** It limits our calls to Groq, but nothing limits clients calling the API.

## Platform

- **Sessions live in memory.** They're lost on restart, and they don't work across several workers.
- **Free Groq tier (~8k tokens a minute).** Two or three plans a minute is the ceiling. Above that, users get a fallback plan.
- **The knowledge base is 6 sample notes (23 sections)**, written for training, not official NICE documentation. Anything outside them (WhatsApp, WFM, Copilot and so on) can only be reported as "not covered".
- **Two requests on the same session at the same time** aren't locked against each other.
- **English only** for input. The plan can cover multilingual IVRs, but the analyst prompt is English.

## Before a real customer demo

1. Fix DEF-08 (the coverage check). It's the most visible quality issue.
2. Add an API key or SSO in front of `/v1/*`.
3. Use a paid LLM tier, or queue requests.
4. Replace the sample notes with approved documentation.
