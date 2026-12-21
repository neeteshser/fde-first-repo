import json
import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import requests
from dotenv import load_dotenv

load_dotenv()
HOST = os.environ["LANGFUSE_HOST"]
AUTH = (os.environ["LANGFUSE_PUBLIC_KEY"], os.environ["LANGFUSE_SECRET_KEY"])


def t(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def secs(o):
    return (t(o["endTime"]) - t(o["startTime"])).total_seconds() if o["endTime"] else 0.0


def fetch(since):
    """All observations since `since`, from the v2 API (the old /traces API is gone on Cloud)."""
    rows, cursor = [], None
    while True:
        params = {"fields": "core,basic,usage", "limit": 1000,
                  "fromStartTime": since.isoformat(),
                  "toStartTime": datetime.now(timezone.utc).isoformat()}
        if cursor:
            params["cursor"] = cursor
        r = requests.get(f"{HOST}/api/public/v2/observations", auth=AUTH, params=params, timeout=30)
        r.raise_for_status()
        body = r.json()
        rows += body["data"]
        cursor = body.get("meta", {}).get("cursor")
        if not cursor or not body["data"]:
            return rows


def build(runs, rows):
    by_trace = defaultdict(list)
    for o in rows:
        by_trace[o["traceId"]].append(o)

    md = ["# Trace report: Day 19", "",
          "| # | Case | Status | Time | LLM calls | Tokens in/out | Cost $ | Failed stages |",
          "|---|---|---|---|---|---|---|---|"]
    stage_times, llm_times, errors = defaultdict(list), [], []
    tot_in = tot_out = tot_cost = 0
    missing = 0

    for i, run in enumerate(runs, start=1):
        obs = by_trace.get(run["trace_id"], [])
        if not obs:
            missing += 1
            md.append(f"| {i} | {run['case']} | {run['status']} | not ingested yet | | | | |")
            continue
        root = next(o for o in obs if o["name"] == "orchestration-run" and o["parentObservationId"]
                    and o["parentObservationId"].startswith("t-"))
        gens = [o for o in obs if o["type"] == "GENERATION"]
        t_in = sum(o["inputUsage"] or 0 for o in gens)
        t_out = sum(o["outputUsage"] or 0 for o in gens)
        cost = sum(o["totalCost"] or 0 for o in gens)
        failed = [o for o in obs if o["type"] == "AGENT" and o["level"] == "ERROR"]
        md.append(f"| {i} | {run['case']} | {run['status']} | {secs(root):.1f}s | {len(gens)} | "
                  f"{t_in}/{t_out} | {cost:.6f} | {len(failed)} |")
        tot_in, tot_out, tot_cost = tot_in + t_in, tot_out + t_out, tot_cost + cost

        for o in obs:
            if o["type"] == "AGENT":
                stage_times[o["name"]].append(secs(o))
            if o["type"] == "GENERATION" and o["level"] != "ERROR":
                llm_times.append(secs(o))
        errors += [f"- run {i}, {o['name']}: {(o['statusMessage'] or '')[:160]}" for o in failed]

    md += ["", f"Total: {tot_in} input / {tot_out} output tokens, ${tot_cost:.6f}"]
    if missing:
        md += ["", f"{missing} run(s) not in Langfuse yet (ingestion can take 10+ minutes). Run again later."]
    md += ["", "## Time per stage", "", "| Stage | Runs | Avg | Max | Total |", "|---|---|---|---|---|"]
    for name, xs in sorted(stage_times.items()):
        md.append(f"| {name} | {len(xs)} | {sum(xs)/len(xs):.2f}s | {max(xs):.2f}s | {sum(xs):.1f}s |")
    if llm_times:
        md += ["", f"Successful LLM calls: {len(llm_times)}, avg {sum(llm_times)/len(llm_times):.1f}s, "
                   f"max {max(llm_times):.1f}s"]
    md += ["", "## Failed stages", ""] + (errors or ["- none"])
    return "\n".join(md) + "\n"


if __name__ == "__main__":
    runs = json.load(open("runs.json"))          # written by run_samples.py
    since = min(t(r["started"]) for r in runs) - timedelta(minutes=1)
    text = build(runs, fetch(since))
    open("TRACE_REPORT.md", "w").write(text)
    print(text)