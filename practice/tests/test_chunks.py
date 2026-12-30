from langchain_core.documents import Document

from rag.chunks import MAX_CHARS, body, make_chunks
from rag.documents import load_folder
from settings import DOCUMENTS


def cut(text):
    section = Document(page_content=text, metadata={"title": "Leave Policy", "heading": "2. Days"})
    return make_chunks([section])


def test_a_short_section_stays_whole_and_gets_its_heading():
    [chunk] = cut("One.\n\nTwo.")
    assert chunk.page_content == "Leave Policy: 2. Days\n\nOne.\n\nTwo."
    assert body(chunk) == "One.\n\nTwo."


def test_the_last_paragraph_comes_back_in_the_next_chunk():
    big = "a" * (MAX_CHARS - 100)
    first, second = cut(f"{big}\n\nThe rule.\n\n{big}")
    assert body(first).endswith("The rule.")
    assert body(second).startswith("The rule.")


def test_a_long_table_repeats_its_header():
    header = "| Form | Use |\n| --- | --- |"
    rows = "\n".join(f"| HR-{n} | {'x' * 80} |" for n in range(40))
    parts = [body(chunk) for chunk in cut(f"{header}\n{rows}")]
    assert len(parts) > 1
    assert all(part.startswith(header) for part in parts)
    assert sum(part.count("| HR-") for part in parts) == 40


def test_no_text_is_lost():
    sections = load_folder(DOCUMENTS)
    chunks = "\n".join(chunk.page_content for chunk in make_chunks(sections))
    for section in sections:
        for line in section.page_content.splitlines():
            assert line.strip() in chunks
