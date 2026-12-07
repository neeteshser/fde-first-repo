"""A small retrieval-augmented support agent that runs entirely on local Ollama models.

Each turn:  rewrite question (memory) -> call tools -> retrieve -> fit context budget -> answer.
Run:  python agent.py          (interactive chat)
      python agent.py --demo   (sample queries, writes sample_outputs.md)
"""
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import requests

OLLAMA = "http://localhost:11434"
CHAT_MODEL = "llama3.2"
EMBED_MODEL = "nomic-embed-text"

HERE = Path(__file__).parent
KB_DIR = HERE / "knowledge_base"
CACHE_FILE = HERE / ".cache" / "embeddings.json"

TOP_K = 4                    # most chunks to consider per question
MIN_SCORE = 0.60             # drop chunks less similar than this (cosine)
RELATIVE_MARGIN = 0.10       # ...or more than this below the best match (absolute scores alone don't separate well)
CONTEXT_TOKEN_BUDGET = 400   # most tokens of retrieved knowledge to put in the prompt
MEMORY_TURNS = 3             # past question/answer pairs to keep

SYSTEM_PROMPT = """You are the customer support assistant for Acme Corp.
Answer using only the facts in <context>. Rules:
- If the context does not contain the answer, say you do not have that information and suggest support@acme.example. Never guess.
- When several rules apply, combine them; an Acme Plus benefit replaces the standard term it differs from.
- Cite the source id in square brackets after each fact, e.g. [shipping.md#Delivery options].
- Be concise: at most 4 sentences."""


# ---------- Knowledge source: chunk, embed, cache ----------

def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)  # rough rule of thumb for English


def load_chunks() -> List[Dict]:
    """Split every markdown file into one chunk per '## ' section, keeping the doc title for context."""
    chunks = []
    for path in sorted(KB_DIR.glob("*.md")):
        title, section, lines = path.stem, None, []
        for line in path.read_text().splitlines() + ["## "]:
            if line.startswith("# "):
                title = line[2:].strip()
            elif line.startswith("## "):
                if section and lines:
                    text = " ".join(lines).strip()
                    chunks.append({
                        "id": f"{path.name}#{section}",
                        "text": f"{title} - {section}: {text}",
                    })
                section, lines = line[3:].strip(), []
            elif line.strip():
                lines.append(line.strip())
    return chunks


def embed(texts: List[str], prefix: str) -> np.ndarray:
    # nomic-embed-text expects a task prefix: "search_document: " for chunks, "search_query: " for questions
    r = requests.post(f"{OLLAMA}/api/embed",
                      json={"model": EMBED_MODEL, "input": [prefix + t for t in texts]}, timeout=120)
    r.raise_for_status()
    vectors = np.array(r.json()["embeddings"], dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def build_index(chunks: List[Dict]) -> np.ndarray:
    """Embed chunks, reusing cached vectors for text that has not changed."""
    cache = json.loads(CACHE_FILE.read_text()) if CACHE_FILE.exists() else {}
    keys = [hashlib.sha256(c["text"].encode()).hexdigest() for c in chunks]
    missing = [i for i, k in enumerate(keys) if k not in cache]
    if missing:
        for i, vec in zip(missing, embed([chunks[i]["text"] for i in missing], "search_document: ")):
            cache[keys[i]] = vec.tolist()
        CACHE_FILE.parent.mkdir(exist_ok=True)
        CACHE_FILE.write_text(json.dumps({k: cache[k] for k in keys}))
    return np.array([cache[k] for k in keys], dtype=np.float32)


# ---------- Tool: order lookup (stands in for a real orders API) ----------

ORDERS = {
    "A1042": {"status": "shipped", "carrier": "FastPost", "shipped_on": "2026-12-04", "eta": "2026-12-09"},
    "A2077": {"status": "delivered", "delivered_on": "2026-11-28"},
    "A3150": {"status": "processing", "note": "awaiting stock, ships within 3 business days"},
}
ORDER_ID = re.compile(r"\b([A-Z]\d{4})\b", re.IGNORECASE)


def get_order_status(order_id: str) -> Dict:
    return ORDERS.get(order_id.upper(), {"error": f"no order found with id {order_id.upper()}"})


# ---------- Agent ----------

def chat(messages: List[Dict], json_mode: bool = False) -> Dict:
    body = {"model": CHAT_MODEL, "messages": messages, "stream": False, "options": {"temperature": 0}}
    if json_mode:
        body["format"] = "json"
    r = requests.post(f"{OLLAMA}/api/chat", json=body, timeout=180)
    r.raise_for_status()
    return r.json()


class SupportAgent:
    def __init__(self):
        self.chunks = load_chunks()
        self.vectors = build_index(self.chunks)
        self.memory: List[Dict] = []  # [{"question": ..., "answer": ...}]

    def rewrite_query(self, question: str) -> str:
        """Memory: turn a follow-up like 'how much is it?' into a standalone search query."""
        if not self.memory:
            return question
        history = "\n".join(f"User: {t['question']}\nAssistant: {t['answer']}" for t in self.memory[-MEMORY_TURNS:])
        prompt = (f"Conversation so far:\n{history}\n\nNew user question: {question}\n\n"
                  'Rewrite the new question as one standalone question that makes sense without the conversation. '
                  'Return JSON: {"query": "..."}')
        try:
            return json.loads(chat([{"role": "user", "content": prompt}], json_mode=True)["message"]["content"])["query"]
        except (KeyError, ValueError):
            return question

    def retrieve(self, query: str) -> List[Dict]:
        scores = self.vectors @ embed([query], "search_query: ")[0]
        ranked = sorted(range(len(self.chunks)), key=lambda i: -scores[i])[:TOP_K]
        cutoff = max(MIN_SCORE, scores[ranked[0]] - RELATIVE_MARGIN)
        return [dict(self.chunks[i], score=float(scores[i])) for i in ranked if scores[i] >= cutoff]

    def fit_budget(self, hits: List[Dict]) -> List[Dict]:
        """Context optimisation: keep the best chunks until the token budget is used up."""
        kept, used = [], 0
        for hit in hits:  # already sorted best first
            cost = estimate_tokens(hit["text"])
            if used + cost > CONTEXT_TOKEN_BUDGET:
                break
            kept.append(hit)
            used += cost
        return kept

    def ask(self, question: str) -> Dict:
        query = self.rewrite_query(question)

        tool_results = {oid.upper(): get_order_status(oid) for oid in ORDER_ID.findall(question)}
        hits = self.retrieve(query)
        context = self.fit_budget(hits)

        context_block = "\n".join(f"[{c['id']}] {c['text']}" for c in context) or "(no relevant documents found)"
        if tool_results:
            context_block += "\n[tool:get_order_status] " + json.dumps(tool_results)

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for turn in self.memory[-MEMORY_TURNS:]:
            messages += [{"role": "user", "content": turn["question"]},
                         {"role": "assistant", "content": turn["answer"]}]
        messages.append({"role": "user", "content": f"<context>\n{context_block}\n</context>\n\nQuestion: {question}"})

        reply = chat(messages)
        answer = reply["message"]["content"].strip()
        self.memory.append({"question": question, "answer": answer})
        return {
            "question": question,
            "search_query": query,
            "tool_results": tool_results,
            "retrieved": [(h["id"], round(h["score"], 3)) for h in hits],
            "in_context": [c["id"] for c in context],
            "prompt_tokens": reply.get("prompt_eval_count"),
            "answer": answer,
        }


# ---------- CLI ----------

def print_trace(result: Dict) -> None:
    if result["search_query"] != result["question"]:
        print(f"  search query : {result['search_query']}")
    if result["tool_results"]:
        print(f"  tool call    : get_order_status -> {result['tool_results']}")
    print(f"  retrieved    : {result['retrieved'] or 'nothing above threshold'}")
    print(f"  prompt tokens: {result['prompt_tokens']}")
    print(f"\nAgent: {result['answer']}\n")


DEMO_QUERIES = [
    "How long does express shipping take?",
    "And how much does it cost?",
    "I'm an Acme Plus member and opened my blender 8 days ago. Can I return it, and what will I get back?",
    "Where is my order A1042?",
    "My coffee machine stopped working after a year. Is it covered?",
    "Who is the CEO of Acme?",
]


def run_demo() -> None:
    agent = SupportAgent()
    lines = ["# Sample query and response outputs", "",
             f"Generated by `python agent.py --demo` with `{CHAT_MODEL}` and `{EMBED_MODEL}` on local Ollama, "
             "at temperature 0. The queries run in order as one conversation, so later ones can use memory.", ""]
    for n, q in enumerate(DEMO_QUERIES, 1):
        print(f"You: {q}")
        r = agent.ask(q)
        print_trace(r)
        lines += [f"## {n}. {q}", ""]
        if r["search_query"] != q:
            lines.append(f"- **Rewritten search query:** {r['search_query']}")
        if r["tool_results"]:
            lines.append(f"- **Tool call:** `get_order_status` → `{json.dumps(r['tool_results'])}`")
        retrieved = ", ".join(f"`{i}` ({s})" for i, s in r["retrieved"]) or "nothing above the similarity threshold"
        lines += [f"- **Retrieved:** {retrieved}",
                  f"- **Prompt tokens:** {r['prompt_tokens']}", "",
                  "**Answer:**", "", "> " + r["answer"].replace("\n", "\n> "), ""]
    (HERE / "sample_outputs.md").write_text("\n".join(lines))
    print("Wrote sample_outputs.md")


def run_chat() -> None:
    agent = SupportAgent()
    print(f"Acme support agent ({len(agent.chunks)} knowledge chunks). Type 'quit' to exit.\n")
    while True:
        try:
            q = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in {"quit", "exit"}:
            break
        if q:
            print_trace(agent.ask(q))


if __name__ == "__main__":
    run_demo() if "--demo" in sys.argv else run_chat()
