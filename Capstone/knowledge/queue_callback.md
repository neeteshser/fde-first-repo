# Queue callback

## When to offer it
Offer a callback when the estimated wait time (EWT) for the skill is above a threshold, for example 5 minutes, or when the caller has waited longer than that. The caller keeps their place in the queue and hangs up; the system calls them back when an agent is close to free.

## Design rules
Confirm the callback number: use the caller's number (ANI) by default and let the caller enter another one. Validate the number format before accepting it. Route callbacks to a callback skill or keep them in the original skill so they are answered in order. Only offer callbacks that can be completed within business hours.

## Retries and failures
Decide how many times to retry an unanswered callback (for example 2 retries, 5 minutes apart) and what happens after the last try. Log every callback result so supervisors can report on callbacks offered, accepted and completed.
