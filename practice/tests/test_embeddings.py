"""Tests what we add to LangChain's embeddings, with a stand-in for Gemini."""

import asyncio

import pytest
from langchain_classic.embeddings import CacheBackedEmbeddings
from langchain_core.stores import InMemoryByteStore

from rag import embeddings


class FakeGemini:
    def __init__(self):
        self.seen = []

    def embed_documents(self, texts):
        self.seen += texts
        return [[1.0, 2.0] for _ in texts]

    def embed_query(self, text):
        self.seen.append(text)
        return [1.0, 2.0]


@pytest.fixture
def gemini(monkeypatch):
    fake = FakeGemini()
    monkeypatch.setattr(embeddings, "gemini", fake)
    return fake


@pytest.fixture
def cached(gemini):
    return CacheBackedEmbeddings.from_bytes_store(
        embeddings.PolicyEmbeddings(),
        InMemoryByteStore(),
        namespace="test",
        query_embedding_cache=True,
        key_encoder="sha256",
    )


def test_the_model_can_tell_questions_from_documents(gemini, cached):
    cached.embed_documents(["Leave Policy: 2. Days\n\nYou get 18 days: enjoy."])
    cached.embed_query("How many days?")
    assert gemini.seen == [
        "title: Leave Policy | text: 2. Days\n\nYou get 18 days: enjoy.",
        "task: search result | query: How many days?",
    ]


def test_the_same_text_is_embedded_only_once(gemini, cached):
    for _ in range(3):
        cached.embed_documents(["Leave Policy: a", "Leave Policy: b"])
        cached.embed_query("How many days?")
    assert len(gemini.seen) == 3


# The Postgres store uses the async methods, so they need the marks too.
def test_the_async_methods_do_the_same(gemini, cached):
    asyncio.run(cached.aembed_documents(["Leave Policy: a"]))
    assert gemini.seen == ["title: Leave Policy | text: a"]


@pytest.mark.parametrize("limit, tries", [("per minute", 3), ("per day", 1)])
def test_it_waits_for_the_next_minute_but_not_for_the_next_day(monkeypatch, limit, tries):
    calls = []

    class Busy:
        def embed_query(self, text):
            calls.append(text)
            if len(calls) < 3:
                raise RuntimeError(f"RESOURCE_EXHAUSTED\nrequests {limit} limit")
            return [1.0]

    monkeypatch.setattr(embeddings, "gemini", Busy())
    monkeypatch.setattr(embeddings.PolicyEmbeddings.embed_query.retry, "sleep", lambda seconds: None)
    try:
        embeddings.PolicyEmbeddings().embed_query("x")
    except RuntimeError:
        pass
    assert len(calls) == tries
