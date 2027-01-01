"""Step 4: keep the chunks and their embeddings in Postgres."""

import asyncio
import sys

from langchain_postgres import Column, PGEngine, PGVectorStore
from langchain_postgres.v2.hybrid_search_config import HybridSearchConfig

from rag.embeddings import DIMENSIONS, embeddings
from settings import DATABASE_URL

TABLE = "hr_chunks"

# The labels we want to filter on or show. Each gets its own column.
COLUMNS = [
    Column("file", "TEXT", nullable=False),
    Column("title", "TEXT", nullable=False),
    Column("code", "TEXT", nullable=False),
    Column("version", "TEXT", nullable=False),
    Column("effective", "TEXT", nullable=False),
    Column("status", "TEXT", nullable=False),
    Column("access", "TEXT", nullable=False),
    Column("site", "TEXT"),  # empty means every site
    Column("heading", "TEXT", nullable=False),
    Column("page", "INTEGER"),  # PDFs only
]

# One more column, with the words of each chunk, ready for keyword search.
WORDS = HybridSearchConfig(tsv_column="words", tsv_lang="english")

# psycopg can't use Windows' default event loop
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

engine = PGEngine.from_connection_string(DATABASE_URL)

def create_table() -> None:
    engine.init_vectorstore_table(
        TABLE,
        vector_size=DIMENSIONS,
        id_column=Column("id", "TEXT"),
        metadata_columns=COLUMNS,
        hybrid_search_config=WORDS,
    )


def open_store() -> PGVectorStore:
    return PGVectorStore.create_sync(
        engine,
        embeddings,
        TABLE,
        id_column="id",
        metadata_columns=[column.name for column in COLUMNS],
        hybrid_search_config=WORDS,
    )
