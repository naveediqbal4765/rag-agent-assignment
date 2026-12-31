"""Step 3: turn text into numbers that stand for its meaning."""

from langchain_classic.embeddings import CacheBackedEmbeddings
from langchain_classic.storage import LocalFileStore
from langchain_core.embeddings import Embeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from tenacity import retry, retry_if_exception_message, stop_after_attempt, wait_fixed

from settings import TOP_FOLDER

DIMENSIONS = 768

gemini = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-2", output_dimensionality=DIMENSIONS
)

# The free tier allows 100 texts a minute. When we hit that limit, wait and try
# again. Any other error stops us at once, such as the limit of 1,000 a day.
patient = retry(
    retry=retry_if_exception_message(match="(?s).*per minute"),
    wait=wait_fixed(20),
    stop=stop_after_attempt(6),
    reraise=True,
)


# This model wants to know if a text is a document or a question, so that a
# question lands near its answer. It reads that from the start of the text, and
# LangChain doesn't add it for us. So we wrap LangChain's class in our own.
class PolicyEmbeddings(Embeddings):
    @patient
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        marked = []
        for text in texts:
            title, rest = text.split(": ", 1)  # make_chunks put the title first
            marked.append(f"title: {title} | text: {rest}")
        return gemini.embed_documents(marked)

    @patient
    def embed_query(self, text: str) -> list[float]:
        return gemini.embed_query(f"task: search result | query: {text}")


# Saves every vector in a folder, so the same text is never embedded twice. The
# namespace is part of each saved name. Change it when you change the model or
# the marks above, or you'll get the old vectors back.
embeddings = CacheBackedEmbeddings.from_bytes_store(
    PolicyEmbeddings(),
    LocalFileStore(TOP_FOLDER / ".embeddings"),
    namespace=f"gemini-embedding-2-{DIMENSIONS}-v1-",
    query_embedding_cache=True,
    key_encoder="sha256",
)
