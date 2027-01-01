"""Reads documents/ into the database. Run it again after a file changes.

npm run ingest               only what is new or changed
npm run ingest -- --fresh    everything again, after a change in embeddings.py
"""

import sys
from pathlib import Path

from langchain_classic.indexes import SQLRecordManager
from langchain_core.indexing import index
from sqlalchemy import create_engine, inspect

from rag.chunks import make_chunks
from rag.documents import load_folder
from rag.store import TABLE, create_table, open_store
from settings import DATABASE_URL, DOCUMENTS


def ingest(folder: Path = DOCUMENTS, fresh: bool = False) -> dict[str, int]:
    if not inspect(create_engine(DATABASE_URL)).has_table(TABLE):
        create_table()

    # Remembers a hash of every chunk we saved. A chunk with the same text and
    # the same labels isn't embedded again.
    records = SQLRecordManager(TABLE, db_url=DATABASE_URL)
    records.create_schema()

    chunks = make_chunks(load_folder(folder))
    print(f"{len(chunks)} chunks. The first time takes some minutes.", flush=True)
    return index(
        chunks,
        records,
        open_store(),
        batch_size=50,
        cleanup="full",  # what is no longer in the folder must not be found
        source_id_key="file",
        key_encoder="sha256",
        force_update=fresh,
    )


if __name__ == "__main__":
    print(ingest(fresh="--fresh" in sys.argv))
