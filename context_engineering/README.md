# Context Engineering: a retrieval-augmented support agent

A small customer-support agent for a fictional company, Acme Corp. It finds the relevant facts in a knowledge base, adds live data from a tool, and gives the model only what it needs to answer, with a source for each fact. Everything runs locally on Ollama. No API keys are needed.

| File | Purpose |
|---|---|
| [agent.py](agent.py) | The agent: chunking, embeddings, retrieval, memory, tool call, context assembly |
| [knowledge_base/](knowledge_base/) | Knowledge source: five short policy documents (returns, shipping, membership, warranty, account) |
| [sample_outputs.md](sample_outputs.md) | Sample queries with what was retrieved and the agent's answers |

## Agent workflow design

```
                       ┌──────────────────────── once, at start-up ────────────────────────┐
                       │ knowledge_base/*.md ─► split into one chunk per "## " section ─►  │
                       │ embed with nomic-embed-text ─► vector index (cached on disk)       │
                       └───────────────────────────────────────────────────────────────────┘

 user question
      │
      ▼
 1. Rewrite query ──── uses memory (last 3 turns) to turn "how much is it?" into a standalone question
      │
      ├──► 2. Tool call ── order id in the question? ─► get_order_status(id) ─► live order data
      │
      ▼
 3. Retrieve ───────── embed the query, cosine similarity against every chunk, take the top 4,
      │                keep only those ≥ 0.60 and within 0.10 of the best match
      ▼
 4. Fit the budget ─── keep the best chunks until 400 tokens of knowledge are used
      │
      ▼
 5. Assemble prompt ── system rules + memory + <context>[source id] chunk … tool result</context> + question
      │
      ▼
 6. Answer ─────────── llama3.2 at temperature 0, answers only from the context and cites source ids
      │
      ▼
 7. Remember ───────── store the question and answer for the next turn
```

## How each concept is applied

| Concept | Where it appears in the agent |
|---|---|
| **Context engineering** | The model never sees the whole knowledge base. Each turn it gets only the rules, recent turns, relevant chunks and tool results, each labelled with its source. |
| **Context window** | Chunks are capped at a 400-token knowledge budget and memory at 3 turns, so prompts stay at 200–550 tokens however large the knowledge base grows. |
| **Memory management** | Recent turns are kept and used twice: to rewrite follow-up questions before searching, and as chat history so the answer reads naturally. |
| **RAG** | Section-level chunks are embedded with `nomic-embed-text` and retrieved by cosine similarity. Answers must come from the retrieved text and cite it. |
| **Tool usage** | `get_order_status` stands in for an orders API. Live data like an order's status can't come from documents, so the agent fetches it and adds the result to the context. |
| **Context optimisation** | A relative score cutoff drops weak matches, the token budget limits how much is included, and each chunk is written to make sense on its own (see below). |

## Design decisions and what the tests showed

- **One chunk per section.** Each policy section is short and covers one topic, so it is retrieved and cited as a unit. The document title is prefixed to every chunk so it still reads clearly on its own.
- **Relative cutoff, not only an absolute one.** Similarity scores don't separate relevant from irrelevant on their own: "Who is the CEO?" still scored 0.65 against unrelated chunks, while the real order question topped out at 0.53. Keeping only chunks near the best match removes most of the noise. The prompt then makes sure the model says "I don't have that information" when what's left is unrelated.
- **Chunks must stand alone.** At first the blender question got the 15% restocking fee wrong: the Acme Plus exception lived in another document, and the 3B model didn't combine the two. Stating the exception inside the "Opened items" section fixed it. Fixing the knowledge base worked better than adding more instructions to the prompt.
- **Tools for live data.** Order status is fetched, not retrieved. Retrieval correctly returns nothing for that question, and the tool result supplies the answer.

**Known limitation:** For "My coffee machine stopped working after a year. Is it covered?", the right warranty sections are retrieved, but llama3.2 (3B) still answers "No, normal wear", even though defects are covered for 2 years. Asking it to quote the relevant facts before answering didn't fix this either. A larger model (for example `llama3.1:8b`) or a check of the answer against the facts is needed for questions that require weighing several rules.

## How to run

Requires Ollama running locally, plus the two models:

```bash
ollama pull llama3.2
ollama pull nomic-embed-text

cd context_engineering
../.venv/bin/python agent.py           # interactive chat
../.venv/bin/python agent.py --demo    # run the sample queries and rewrite sample_outputs.md
```

Python dependencies: `requests` and `numpy`. Embeddings are cached in `.cache/`, which git ignores, and are recomputed only for chunks whose text changes.
