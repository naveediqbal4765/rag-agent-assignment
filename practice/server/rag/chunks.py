"""Step 2: cut the sections into chunks, small enough to search and to read."""

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

MAX_CHARS = 1500  # about 250 words
OVERLAP_CHARS = 300  # how much of a chunk may come back at the start of the next

# Tries to cut between paragraphs first. Only if a piece is still too long does
# it cut between lines, and then between sentences.
splitter = RecursiveCharacterTextSplitter(
    chunk_size=MAX_CHARS,
    chunk_overlap=OVERLAP_CHARS,
    separators=["\n\n", "\n", ". ", " "],
)


# One section is one chunk, because a section is about one thing. Only a section
# that is too long is cut into several. Each chunk keeps the section's metadata.
def make_chunks(sections: list[Document]) -> list[Document]:
    ready = [
        Document(page_content=cut_long_tables(section.page_content), metadata=section.metadata)
        for section in sections
    ]
    chunks = splitter.split_documents(ready)
    # The title and headings go into the text, so the search can find them too.
    for chunk in chunks:
        labels = chunk.metadata
        chunk.page_content = f"{labels['title']}: {labels['heading']}\n\n{chunk.page_content}"
    return chunks


# The text without the line that make_chunks put on top.
def body(chunk: Document) -> str:
    return chunk.page_content.split("\n\n", 1)[1]


# The splitter doesn't know what a table is. It would cut between two rows, and a
# row without its header means nothing: "G5–G8 | 60 days" of what? So we cut long
# tables ourselves first, and give each part the header again.
def cut_long_tables(text: str) -> str:
    blocks = []
    for block in text.split("\n\n"):
        if block.strip().startswith("|") and len(block) > MAX_CHARS:
            blocks += split_table(block.strip())
        else:
            blocks.append(block)
    return "\n\n".join(blocks)


def split_table(table: str) -> list[str]:
    lines = table.splitlines()
    header, rows = lines[:2], lines[2:]
    parts = []
    current: list[str] = []
    for row in rows:
        if current and len("\n".join([*header, *current, row])) > MAX_CHARS:
            parts.append("\n".join([*header, *current]))
            current = []
        current.append(row)
    parts.append("\n".join([*header, *current]))
    return parts
