"""Score a saved run with Ragas. Judge = gpt-oss-120b (a bigger model than the one answering)."""
import json
import sys

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from ragas import EvaluationDataset, RunConfig, evaluate
from ragas.cache import DiskCacheBackend
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import Faithfulness, IDBasedContextPrecision, IDBasedContextRecall, ResponseRelevancy

load_dotenv()
name = sys.argv[1] if len(sys.argv) > 1 else "baseline"
data = json.load(open(f"results_{name}.json"))
rows = [r for r in data["rows"] if r["type"] != "unanswerable"]   # refusals are tested in pytest

cache = DiskCacheBackend(".ragas_cache")          # re-running costs no API calls
judge = LangchainLLMWrapper(ChatGroq(model="openai/gpt-oss-120b", temperature=0,
                                     reasoning_effort="low", max_retries=2), cache=cache)
emb = LangchainEmbeddingsWrapper(HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2"),
                                 cache=cache)

dataset = EvaluationDataset.from_list([{
    "user_input": r["question"],
    "response": r["answer"],
    "retrieved_contexts": [c["text"] for c in r["contexts"]],
    "reference": r["expected_answer"],
    "retrieved_context_ids": sorted({str(c["page"]) for c in r["contexts"]}),
    "reference_context_ids": [str(p) for p in r["expected_pages"]],
} for r in rows])

metrics = [IDBasedContextPrecision(), IDBasedContextRecall(),      # retrieval, by page, no LLM
           Faithfulness(), ResponseRelevancy(strictness=1)]          # answer quality, LLM judge

result = evaluate(dataset, metrics=metrics, llm=judge, embeddings=emb,
                  run_config=RunConfig(max_workers=2, timeout=120, max_retries=6, max_wait=60))
df = result.to_pandas()
df.insert(0, "id", [r["id"] for r in rows])
df.insert(1, "type", [r["type"] for r in rows])
cols = ["id_based_context_precision", "id_based_context_recall", "faithfulness", "answer_relevancy"]
df[["id", "type"] + cols].to_csv(f"ragas_{name}.csv", index=False)
print(df[["id", "type"] + cols].round(2).to_string(index=False))
print("\nmean:", df[cols].mean().round(3).to_dict())