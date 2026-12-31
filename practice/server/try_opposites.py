from langchain_core.vectorstores import InMemoryVectorStore

from rag.embeddings import embeddings

store = InMemoryVectorStore(embeddings)
store.add_texts([
    "Policy: Refunds are allowed",
    "Policy: Refunds are not allowed",
    "Policy: The warehouse opens at six",
])

for doc, score in store.similarity_search_with_score("Can I get a refund?", k=3):
    print(f"{score:.3f}  {doc.page_content}")