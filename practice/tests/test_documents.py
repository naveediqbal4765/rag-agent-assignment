from rag.documents import PolicyLoader, load_folder, repeated_lines, split_sections
from settings import DOCUMENTS


def load(file):
    return PolicyLoader(DOCUMENTS / file).load()


def section(sections, start):
    return next(
        s for s in sections if s.metadata["heading"].split(" > ")[-1].startswith(start)
    )


def test_a_section_knows_the_headings_above_it():
    lines = [("# Title", None), ("## 2. Leave", None), ("### 2.1 Days", None), ("18", None)]
    assert split_sections(lines) == [("2. Leave > 2.1 Days", "18", None)]


def test_a_new_heading_ends_the_smaller_ones_above_it():
    lines = [("## 1. A", None), ("### 1.1 B", None), ("x", None), ("## 2. C", None), ("y", None)]
    assert [heading for heading, _, _ in split_sections(lines)] == ["1. A > 1.1 B", "2. C"]


def test_every_file_is_loaded():
    files = {document.metadata["file"] for document in load_folder(DOCUMENTS)}
    assert len(files) == len(list(DOCUMENTS.iterdir()))


def test_markdown_labels():
    labels = load("karachi-site-addendum.md")[0].metadata
    assert (labels["code"], labels["site"], labels["access"]) == (
        "HR-ADD-KHI", "Karachi", "everyone",
    )


def test_confidential_files_are_labelled():
    for file, access in [
        ("confidential-salary-bands-2026.md", "hr"),
        ("confidential-manager-guide-to-difficult-cases.md", "managers"),
    ]:
        assert {document.metadata["access"] for document in load(file)} == {access}


def test_pdf_labels_headings_and_pages():
    sections = load("health-insurance-guide.pdf")
    labels = section(sections, "3. Which plan").metadata
    assert (labels["title"], labels["code"]) == ("Health Insurance Guide", "HR-GD-02")
    assert labels["page"] == 2


def test_pdf_tables_keep_their_columns():
    text = section(load("health-insurance-guide.pdf"), "3. Which plan").page_content
    assert "|  | Plan A | Plan B | Plan C |" in text
    assert "| Glasses, per person per year | Not covered | PKR 15,000 | PKR 30,000 |" in text


def test_pdf_headers_and_footers_are_gone():
    for path in DOCUMENTS.glob("*.pdf"):
        text = "\n".join(document.page_content for document in PolicyLoader(path).load())
        assert "(Pvt) Ltd HR-" not in text
        assert "Page 2 of" not in text


def test_only_lines_on_every_page_are_repeated():
    pages = [["Page 1 of 2", "Hello"], ["Page 2 of 2", "Bye"]]
    assert repeated_lines(pages) == {"Page 0 of 0"}
