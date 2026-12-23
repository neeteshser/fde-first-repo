"""Look for leaked keys in the repo, its git history, and our own outputs. Values are never printed."""
import logging
import os
import re
import subprocess

PATTERNS = {
    "groq_key": r"gsk_[A-Za-z0-9]{20,}",
    "langfuse_public": r"pk-lf-[0-9a-f-]{20,}",
    "langfuse_secret": r"sk-lf-[0-9a-f-]{20,}",
    "openai_key": r"sk-(?:proj-)?[A-Za-z0-9_-]{30,}",
    "aws_key": r"AKIA[0-9A-Z]{16}",
    "private_key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
}
RX = re.compile("|".join(f"(?P<{k}>{v})" for k, v in PATTERNS.items()))


def find_secrets(text):
    return [m.lastgroup for m in RX.finditer(text)]


def mask(text):
    return RX.sub(lambda m: f"[{m.lastgroup} hidden]", text)


class SecretFilter(logging.Filter):
    """Attach to any logger: keys are masked before a log line is written."""
    def filter(self, record):
        record.msg = mask(str(record.msg))
        record.args = tuple(mask(str(a)) for a in record.args) if record.args else record.args
        return True


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, errors="ignore").stdout


def scan_repo(root):
    report = {"tracked_files": [], "git_history": [], "env_files": [], "env_tracked": []}
    for f in git("ls-files", cwd=root).split():
        try:
            hits = find_secrets(open(os.path.join(root, f), errors="ignore").read())
        except (IsADirectoryError, FileNotFoundError):
            continue
        report["tracked_files"] += [(f, h) for h in hits]
    report["git_history"] = find_secrets(git("log", "--all", "-p", "--no-color", cwd=root))
    ignored = git("ls-files", "--others", "--ignored", "--exclude-standard", cwd=root).split()
    report["env_files"] = [f for f in ignored if os.path.basename(f) == ".env"]
    report["env_tracked"] = [f for f in git("ls-files", cwd=root).split() if os.path.basename(f) == ".env"]
    return report


def scan_langfuse(env_path, since="2026-12-01T00:00:00Z"):
    """Our traces are logs too: check every prompt and output sent to Langfuse (day 19)."""
    import requests
    from dotenv import dotenv_values
    env = dotenv_values(env_path)
    auth, host = (env["LANGFUSE_PUBLIC_KEY"], env["LANGFUSE_SECRET_KEY"]), env["LANGFUSE_HOST"]
    rows, cursor, hits = 0, None, []
    while True:
        params = {"fields": "core,io", "fromStartTime": since, "limit": 1000, **({"cursor": cursor} if cursor else {})}
        body = requests.get(f"{host}/api/public/v2/observations", auth=auth, params=params, timeout=30).json()
        for o in body["data"]:
            rows += 1
            hits += [(o["name"], h) for h in find_secrets(f"{o.get('input')} {o.get('output')}")]
        cursor = body.get("meta", {}).get("cursor")
        if not cursor or not body["data"]:
            return rows, hits


if __name__ == "__main__":
    root = git("rev-parse", "--show-toplevel", cwd=".").strip() or ".."
    r = scan_repo(root)
    print("keys in tracked files:", r["tracked_files"] or "none")
    print("keys anywhere in git history:", len(r["git_history"]))
    print(".env files committed:", r["env_tracked"] or "none")
    print(f".env copies on disk (git-ignored): {len(r['env_files'])}")
    for f in r["env_files"]:
        print("  -", f)
    if os.path.exists(".env") and "LANGFUSE_HOST" in open(".env").read():
        n, hits = scan_langfuse(".env")
        print(f"Langfuse observations checked: {n}, keys found: {hits or 'none'}")