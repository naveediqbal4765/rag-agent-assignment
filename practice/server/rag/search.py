"""Step 5: find the chunks that can answer a question."""

from functools import cache

from langchain_core.documents import Document

from rag.chunks import body
from rag.store import open_store

LIMIT = 6  # chunks we give the model

store = cache(open_store)  # opened at the first search, and then kept


def search(question: str, limit: int = LIMIT) -> list[Document]:
    # None: search by meaning only. We look at the words in lecture 7.
    return store().similarity_search(question, k=limit, hybrid_search_config=None)


# A chunk as plain data: for the prompt, for the page and for saving.
def as_source(chunk: Document) -> dict:
    return {"id": chunk.id, "text": body(chunk), **chunk.metadata}
