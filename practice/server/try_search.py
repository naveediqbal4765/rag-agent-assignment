"""A tiny search over three documents, in memory. Try it:

uv run python server/try_search.py "Can I keep my unused holidays?"
"""

import sys

from langchain_core.vectorstores import InMemoryVectorStore

from rag.chunks import make_chunks
from rag.documents import PolicyLoader
from rag.embeddings import embeddings
from settings import DOCUMENTS

FILES = ["leave-policy.md", "remote-working-policy.md", "equipment-policy.md"]

sections = [section for file in FILES for section in PolicyLoader(DOCUMENTS / file).load()]
chunks = make_chunks(sections)
store = InMemoryVectorStore(embeddings)
store.add_documents(chunks)  # embeds every chunk, and keeps the vectors

for chunk, score in store.similarity_search_with_score(sys.argv[1], k=5):
    print(f"{score:.3f}  {chunk.metadata['title']}: {chunk.metadata['heading']}")
