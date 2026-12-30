import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

TOP_FOLDER = Path(__file__).parents[2]  # the folder with .env and documents/
DOCUMENTS = TOP_FOLDER / "documents"

load_dotenv(TOP_FOLDER / ".env")  # puts GEMINI_API_KEY in the environment

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5433/rag"
)

# The model that writes the answers. If it's overloaded, or we hit the free
# tier's limit of requests per minute, LangChain waits and tries again.
model = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    # A little thinking: without it, "the documents don't mention shares" often
    # became "we don't offer shares".
    thinking_level="medium",
    timeout=60,
    max_retries=6,
)
