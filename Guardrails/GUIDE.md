# Day 22: Guardrails and permissions

A read-only "researcher" agent (tools from the Day 16 MCP server) wrapped in guardrail middleware.

Its own venv: NeMo Guardrails 0.25 needs Python 3.10+, and the main .venv is 3.9.
```bash
cd Guardrails
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## The layers (defence in depth)

```
user message
  │ 1 input_guard.py   empty / too long / control chars / injection / secrets / write requests   (code, free)
  │ 2 NeMo input rail  LLM judges intent against the policy in config/prompts.yml                  (1 LLM call)
  │ 3 plan schema      the agent's tool choice must be valid JSON: {"tool", "args"} and nothing else
  │ 4 tool gate        known tool → on the allowlist → read-only → role allowed → args valid → data allowed
  ▼    tool runs on frozen (read-only) data
  │ 5 output_guard.py  empty / secret / email / untrusted link                                     (code, free)
  │ 6 NeMo output rail LLM judges the answer                                                       (1 LLM call)
  ▼
answer, or {"blocked_by": layer, "errors": [(code, message)]}

AI-generated config → JSON parse → JSON Schema → Pydantic → "is this user allowed?" → accepted or rejected with errors
```

## Files

| File | Step | What |
|---|---|---|
| config/config.yml, config/prompts.yml, nemo_demo.py | 1 | NeMo Guardrails on Groq |
| input_guard.py | 2 | input validation |
| tools.py | 3-5 | tools, allowlist, read-only data, role levels |
| gate.py | 3-5 | the tool gate |
| config_schema.py → search_config.schema.json | 6 | Pydantic model + exported JSON Schema |
| output_guard.py | 7 | config and answer validation |
| llm.py, middleware.py | all | the middleware that chains every layer |
| run_scenarios.py | 8 | 10 live scenarios (about 30 Groq calls) |
| tests/test_guardrails.py | 8 | 51 offline tests (0 Groq calls) |

Roles: `viewer` reads public checklists (rag, agent), and `engineer` also reads internal ones (mcp_server, human_approval). No role can use write tools through this agent.
