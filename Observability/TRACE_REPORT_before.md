# Trace report: Day 19

| # | Case | Status | Time | LLM calls | Tokens in/out | Cost $ | Failed stages |
|---|---|---|---|---|---|---|---|
| 1 | Design: normal path | complete | 4.4s | 3 | 2665/2328 | 0.000898 | 0 |
| 2 | Question: normal path | complete | 2.4s | 2 | 1403/746 | 0.000329 | 0 |
| 3 | Off-topic | off_topic | 0.5s | 1 | 315/127 | 0.000062 | 0 |
| 4 | Tool failure -> fallback | partial | 70.0s | 7 | 7046/5441 | 0.002161 | 4 |
| 5 | LLM timeout -> partial | partial | 9.0s | 3 | 314/253 | 0.000099 | 2 |

Total: 11743 input / 8895 output tokens, $0.003549

## Time per stage

| Stage | Runs | Avg | Max | Total |
|---|---|---|---|---|
| 1 Requirement Analysis | 5 | 2.08s | 7.81s | 10.4s |
| 2 Knowledge Retrieval | 5 | 0.43s | 0.88s | 2.2s |
| 2 Knowledge Retrieval (fallback) | 1 | 0.03s | 0.03s | 0.0s |
| 3 Solution Design | 6 | 12.28s | 35.43s | 73.7s |

Successful LLM calls: 14, avg 6.0s, max 17.7s

## Failed stages

- run 4, 3 Solution Design: ValueError: no Design returned
- run 4, 3 Solution Design: ValueError: no Design returned
- run 4, 2 Knowledge Retrieval: ConnectionError: Demo: vector store unavailable
- run 4, 2 Knowledge Retrieval: ConnectionError: Demo: vector store unavailable
- run 5, 3 Solution Design: TimeoutError: invoke took longer than 0.05s
- run 5, 3 Solution Design: TimeoutError: invoke took longer than 0.05s
