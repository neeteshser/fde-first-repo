"""RAG pipeline: ingestion, keyword search and the fallback (vector search is tested through MCP)."""
import rag


def test_every_section_is_a_chunk_with_an_id():
    assert len(rag.CHUNKS) >= 20
    assert all("#" in c.metadata["id"] and c.page_content for c in rag.CHUNKS)


def test_keyword_search_finds_exact_terms():
    hits = rag.search("PCI card payments DTMF", 2, vector=False)
    assert hits[0]["id"] == "recording_compliance#2" and hits[0]["mode"] == "keyword"


def test_no_searchable_words_finds_nothing():
    assert rag.search("the and of", 3, vector=False) == []


def test_keyword_fallback_when_vector_index_fails(monkeypatch):
    def broken():
        raise ConnectionError("vector index down")
    monkeypatch.setattr(rag, "store", broken)
    hits = rag.search("callback when wait is long", 3)
    assert hits and all(h["mode"] == "keyword" for h in hits)
