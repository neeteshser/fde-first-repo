"""RAG pipeline: PDF loading, chunking, vector search, keyword search. No API calls."""
import tools


def test_pdf_is_chunked():
    assert len(tools.PAGES) >= 10
    assert len(tools.CHUNKS) > len(tools.PAGES)                   # pages are split into chunks
    assert all(len(c.page_content) <= 500 for c in tools.CHUNKS)


def test_vector_search_result_shape():
    hits = tools.vector_search("What is semantic search?")
    assert 1 <= len(hits) <= 3
    for h in hits:
        assert set(h) == {"page", "score", "text", "source"}
        assert h["source"] == "vector" and h["score"] >= tools.THRESHOLD


def test_vector_search_off_topic_returns_nothing():
    assert tools.vector_search("chocolate cake recipe with strawberries") == []


def test_keyword_search_finds_exact_term():
    hits = tools.keyword_search("hybrid")
    assert hits and all("hybrid" in h["text"].lower() for h in hits)


def test_keyword_search_ignores_stop_words():
    assert tools.keyword_search("the and of is") == []
