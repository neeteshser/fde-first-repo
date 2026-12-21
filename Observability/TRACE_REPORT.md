# Trace report: Day 19

| # | Case | Status | Time | LLM calls | Tokens in/out | Cost $ | Failed stages |
|---|---|---|---|---|---|---|---|
| 1 | Design: normal path | complete | 14.3s | 2 | 1343/1165 | 0.000450 | 0 |
| 2 | Question: normal path | complete | 2.8s | 2 | 1403/761 | 0.000334 | 0 |
| 3 | Off-topic | off_topic | 0.7s | 1 | 315/123 | 0.000061 | 0 |
| 4 | Tool failure -> fallback | complete | 2.7s | 2 | 1436/1230 | 0.000477 | 2 |
| 5 | LLM timeout -> partial | partial | 5.5s | 3 | 314/250 | 0.000099 | 2 |

Total: 4811 input / 3529 output tokens, $0.001420

## Time per stage

| Stage | Runs | Avg | Max | Total |
|---|---|---|---|---|
| 1 Requirement Analysis | 5 | 0.73s | 0.99s | 3.7s |
| 2 Knowledge Retrieval | 5 | 3.15s | 11.49s | 15.8s |
| 2 Knowledge Retrieval (fallback) | 1 | 0.01s | 0.01s | 0.0s |
| 3 Solution Design | 5 | 1.24s | 1.69s | 6.2s |

Successful LLM calls: 8, avg 1.0s, max 1.6s

## Failed stages

- run 4, 2 Knowledge Retrieval: ConnectionError: Demo: vector store unavailable
- run 4, 2 Knowledge Retrieval: ConnectionError: Demo: vector store unavailable
- run 5, 3 Solution Design: TimeoutError: invoke took longer than 0.05s
- run 5, 3 Solution Design: TimeoutError: invoke took longer than 0.05s
