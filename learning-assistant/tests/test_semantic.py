"""Semantic retrieval with the real all-MiniLM-L6-v2 model and ChromaDB (skipped if the model is unavailable)."""
import pytest

from app import config, db
from app.services import ingest, knowledge
from app.services.retrieval import retriever


@pytest.fixture(scope="module")
def semantic():
    config.DISABLE_EMBEDDINGS = False
    retriever._tried, retriever._embedder, retriever._embed_error = False, None, None
    if not retriever.semantic:
        pytest.skip(f"embedding model unavailable: {retriever._embed_error}")
    yield retriever
    config.DISABLE_EMBEDDINGS = True
    retriever._tried, retriever._embedder = False, None


def test_semantic_finds_paraphrase_without_shared_keywords(semantic, client):
    s = knowledge.create_subject("Semantic test", None)["id"]
    text = (b"# Cooking\n\nBoil the pasta in salted water for ten minutes and then drain it before adding the sauce.\n\n"
            b"# Cars\n\nThe engine burns fuel in its cylinders and the pistons turn the crankshaft which drives the wheels.\n\n"
            b"# Gardening\n\nWater the tomato plants every morning and give them plenty of sunlight and compost.\n")
    d = ingest.add_document(s, "mixed.md", text)
    res = semantic.search(s, "how do I prepare spaghetti noodles", k=3, source="user")
    assert res["method"] == "semantic+keyword" and res["hits"][0]["heading"] == "Cooking"
    assert res["hits"][0]["semantic"] > 0.2
    junk = semantic.search(s, "quantum chromodynamics gluon confinement", k=3, source="user")
    assert not junk["relevant"]
    # idempotent: re-indexing does not duplicate vectors; delete removes them
    n = semantic._collection().count()
    ingest.reindex_document(d["id"])
    assert semantic._collection().count() == n
    ingest.delete_document(d["id"])
    assert semantic._collection().count() == n - d["chunk_count"]
    knowledge.delete_subject(s)


def test_builtin_notes_are_embedded_and_status_reports_model(semantic):
    res = semantic.search("cn", "what protocol finds the MAC address for an IP", k=3, source="builtin")
    assert res["hits"][0]["topic_id"] == "mac-arp"
    st = semantic.status()
    assert st["method"] == "semantic+keyword" and "MiniLM" in st["embedding_model"]
