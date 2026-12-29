"""Runs the demo scenarios against the running API and writes DEMO_RESULTS.md.
Start the API first: uvicorn api:app --port 8010"""
import json
import sys
import time

import httpx

API = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8010"
client = httpx.Client(base_url=API, timeout=180)
sessions, lines = {}, ["# Demo results", "", f"API: {API}", ""]

ready = client.get("/ready").json()
lines += [f"Ready: MCP connected = {ready['mcp_connected']}, tools = {ready['mcp_tools']}, "
          f"knowledge sections = {ready['knowledge_sections']}, model = {ready['llm_model']}", ""]

for s in json.load(open("scenarios.json")):
    body = {"requirement": s["requirement"]}
    if s.get("follow_up_of"):
        body["session_id"] = sessions[s["follow_up_of"]]
    if s.get("simulate"):
        body["simulate"] = s["simulate"]
    start = time.time()
    r = client.post("/v1/plans", json=body)
    d = r.json()
    lines += [f"## {s['id']}: {s['title']}", "", f"> {s['requirement']}", ""]
    if r.status_code != 200:
        lines += [f"HTTP {r.status_code}: `{d['error']['code']}`: {d['error']['message']}", ""]
        print(s["id"], r.status_code, d["error"]["code"])
        continue
    sessions[s["id"]] = d["session_id"]
    lines += [f"**Status:** {d['status']} · turn {d['turn']} · {d['seconds']} s · session `{d['session_id']}`", "",
              d["summary"], ""]
    if d.get("requirements"):
        q = d["requirements"]
        lines += [f"Extracted: channels {q['channels']}, languages {q['languages']}, features {q['features']}", ""]
    for i, st in enumerate(d["steps"], 1):
        lines.append(f"{i}. **{st['title']}** ({st['cxone_feature']}): {st['details']} "
                     f"[{', '.join(st['citations'])}]")
    if d["steps"]:
        lines.append("")
    for name in ("risks", "warnings"):
        if d[name]:
            lines += [f"**{name.capitalize()}:**"] + [f"- {x}" for x in d[name]] + [""]
    if d["checklists"]:
        lines += ["**Checklists:** " + ", ".join(c["title"] for c in d["checklists"]), ""]
    if d.get("trace"):
        lines += ["Trace: " + " → ".join(d["trace"]), ""]
    print(s["id"], d["status"], f"{time.time() - start:.1f}s", len(d["steps"]), "steps")

open("DEMO_RESULTS.md", "w").write("\n".join(lines))
print("wrote DEMO_RESULTS.md")
