"""Live end-to-end validation: run the acceptance scenarios against the real API (real Groq, real MCP),
check each result against what we expected, score answer quality, and write ../Validation/ACCEPTANCE_RESULTS.md.
Usage: python validate_live.py [base_url]     (the API must be running, APP_ENV=dev)"""
import json
import re
import sys
import time
from pathlib import Path

import httpx

import rag

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8010"
OUT = Path("../Validation/ACCEPTANCE_RESULTS.md")
PAUSE = 25                     # seconds between LLM scenarios: the free Groq tier allows ~8k tokens a minute
GROUNDED_MIN = 0.3             # share of a step's words that must appear in the sources it cites
WORD = re.compile(r"[a-z][a-z-]{3,}")


def words(text):
    return {w for w in WORD.findall(text.lower()) if w not in rag.STOP}


def grounded(step):
    """How much of the step's text is backed by the sources it cites (0..1)."""
    mine = words(step["title"] + " " + step["details"])
    cited = set().union(*(words(rag.BY_ID[c].page_content) for c in step["citations"] if c in rag.BY_ID))
    return len(mine & cited) / len(mine) if mine else 0.0


def check(s, r, body):
    """Compare one response with the scenario's expectations. Returns (passed, notes, quality)."""
    exp, notes, quality = s["expect"], [], {}
    if "http" in exp:
        ok = r.status_code == exp["http"] and body.get("error", {}).get("code") == "invalid_input"
        return ok, [f"HTTP {r.status_code} {body.get('error', {}).get('code')}"], quality
    if r.status_code != 200:
        return False, [f"HTTP {r.status_code}: {body}"], quality
    steps, sources = body["steps"], body["sources"]
    ids, text = {x["id"] for x in sources}, json.dumps(steps).lower()
    if body["status"] not in exp["status"]:
        notes.append(f"status {body['status']}, expected {exp['status']}")
    if exp.get("turn") and body["turn"] != exp["turn"]:
        notes.append(f"turn {body['turn']}")
    if exp.get("no_steps") and steps:
        notes.append(f"{len(steps)} steps returned")
    for doc in exp.get("docs", []):
        if not any(i.startswith(doc + "#") for i in ids):
            notes.append(f"source {doc} not retrieved")
    for any_of in exp.get("covers", []):
        if not any(w in text for w in any_of):
            notes.append(f"plan does not cover {any_of[0]}")
    for t in exp.get("checklists", []):
        if t not in {c["topic"] for c in body["checklists"]}:
            notes.append(f"checklist {t} missing")
    for ch in exp.get("channels", []):
        if not any(ch in c.lower() for c in (body.get("requirements") or {}).get("channels", [])):
            notes.append(f"channel {ch} missing")
    if exp.get("risk_has") and not any(exp["risk_has"] in x.lower() for x in body["risks"]):
        notes.append(f"no risk saying '{exp['risk_has']}'")
    if exp.get("warning_has") and not any(exp["warning_has"] in w for w in body["warnings"]):
        notes.append(f"no warning '{exp['warning_has']}'")
    for raw in exp.get("not_in_response", []):
        if raw in r.text:
            notes.append(f"sensitive value '{raw[:6]}...' in response")
    if steps:
        bad = [c for st in steps for c in st["citations"] if c not in ids]
        scores = [grounded(st) for st in steps]
        quality = {"steps": len(steps), "valid_citations": not bad, "grounded_avg": round(sum(scores) / len(scores), 2),
                   "weak_steps": sum(x < GROUNDED_MIN for x in scores)}
        if bad:
            notes.append(f"invented citations {bad}")
        if quality["weak_steps"]:
            notes.append(f"{quality['weak_steps']} step(s) weakly grounded")
    return not notes, notes, quality


def main():
    client = httpx.Client(base_url=BASE, timeout=240)
    ready = client.get("/ready").json()
    sessions, rows, details = {}, [], []
    for s in json.loads(Path("../Validation/acceptance.json").read_text()):
        payload = {"requirement": s["requirement"]}
        if s.get("follow_up_of"):
            payload["session_id"] = sessions[s["follow_up_of"]]
        if s.get("simulate"):
            payload["simulate"] = s["simulate"]
        start = time.time()
        r = client.post("/v1/plans", json=payload)
        body = r.json()
        retried = False
        if r.status_code == 200 and "fallback" not in s["expect"]["status"] and \
                any("rate_limit" in w for w in body["warnings"]):          # free tier ran out: wait and retry once
            time.sleep(65)
            retried = True
            r = client.post("/v1/plans", json=payload)
            body = r.json()
        seconds = round(time.time() - start, 1)
        sessions[s["id"]] = body.get("session_id")
        passed, notes, q = check(s, r, body)
        if retried:
            notes.append("retried once after a Groq rate limit")
        status = body.get("status", r.status_code)
        rows.append(f"| {s['id']} | {s['title']} | {status} | {'PASS' if passed else 'FAIL'} | "
                    f"{q.get('steps', '-')} | {q.get('grounded_avg', '-')} | {seconds} | {'; '.join(notes) or '-'} |")
        details.append(f"### {s['id']}: {s['title']}\n\n**Requirement:** {s['requirement']}\n\n"
                       f"**Expected:** `{json.dumps(s['expect'])}`\n\n**Got:** status `{status}`, "
                       f"warnings {body.get('warnings', [])}, trace `{' → '.join(body.get('trace', []))}`\n\n"
                       + "".join(f"- {st['title']} ({st['cxone_feature']}) — cites {', '.join(st['citations'])}, "
                                 f"grounded {grounded(st):.2f}\n" for st in body.get("steps", []))
                       + "".join(f"- Risk: {x}\n" for x in body.get("risks", [])))
        print(s["id"], "PASS" if passed else "FAIL", status, seconds, notes)
        if r.status_code == 200 and not s.get("simulate") and body.get("trace", [""])[0] != "analyse(blocked)":
            time.sleep(PAUSE)

    passed = sum("| PASS |" in r for r in rows)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(
        "# Acceptance results (live)\n\n"
        f"Run: {time.strftime('%Y-%m-%d %H:%M')} against {BASE} · model {ready['llm_model']} · "
        f"MCP connected {ready['mcp_connected']} · {ready['knowledge_sections']} knowledge sections\n\n"
        f"**{passed}/{len(rows)} scenarios passed.** Grounded = share of a step's words found in the sources it "
        f"cites (a step under {GROUNDED_MIN} is flagged).\n\n"
        "| ID | Scenario | Status | Result | Steps | Grounded | Seconds | Notes |\n|---|---|---|---|---|---|---|---|\n"
        + "\n".join(rows) + "\n\n## Details\n\n" + "\n".join(details))
    print(f"{passed}/{len(rows)} passed, wrote {OUT}")


if __name__ == "__main__":
    main()
