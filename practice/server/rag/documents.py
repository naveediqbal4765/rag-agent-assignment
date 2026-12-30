"""Step 1: read a file into LangChain Documents, one for each section."""

import re
from collections.abc import Iterator
from pathlib import Path

import pdfplumber
import yaml
from langchain_core.document_loaders import BaseLoader
from langchain_core.documents import Document

# The files say who they're for in words. We need something a filter can use.
ACCESS = {"managers only": "managers", "hr only": "hr"}

HEADING = re.compile(r"^(#{1,3}) (.+)$")


# A loader turns a file into Documents: a text (page_content) with its labels
# (metadata). LangChain has loaders for many kinds of files. We wrote our own,
# because these PDFs need care.
class PolicyLoader(BaseLoader):
    def __init__(self, path: Path):
        self.path = path

    def lazy_load(self) -> Iterator[Document]:
        if self.path.suffix == ".pdf":
            facts, lines = read_pdf(self.path)
        else:
            facts, lines = read_markdown(self.path)
        labels = {
            "file": self.path.name,
            "title": facts["title"],
            "code": facts["id"],
            "version": str(facts["version"]),
            "effective": str(facts["effective"]),
            "status": facts["status"],
            "access": ACCESS.get(facts["audience"], "everyone"),  # who may read it
            "site": facts.get("site"),  # only for people at this site, or None for all
        }
        for heading, text, page in split_sections(lines):
            yield Document(
                page_content=text, metadata={**labels, "heading": heading, "page": page}
            )


def load_folder(folder: Path) -> list[Document]:
    paths = sorted(path for path in folder.iterdir() if path.suffix in (".md", ".pdf"))
    return [section for path in paths for section in PolicyLoader(path).load()]


# Markdown: the facts are at the top, between two lines of ---.
def read_markdown(path: Path) -> tuple[dict, list[tuple[str, None]]]:
    _, facts, text = path.read_text().split("---\n", 2)
    return yaml.safe_load(facts), [(line, None) for line in text.splitlines()]


# Walks through the lines. Each heading ends one section and starts the next.
# Returns the heading, the text and the page of each. The heading has the ones
# above it too: "2. Annual leave > 2.6 Carrying days over".
def split_sections(lines: list[tuple[str, int | None]]) -> list[tuple[str, str, int | None]]:
    sections = []
    trail: dict[int, str] = {}  # the headings we're under, by level
    text: list[str] = []
    page = None

    def finish() -> None:
        body = "\n".join(text).strip()
        if body:
            heading = " > ".join(trail[level] for level in sorted(trail)) or "Introduction"
            sections.append((heading, body, page))

    for line, line_page in lines:
        if match := HEADING.match(line):
            finish()
            level = len(match[1])
            trail = {k: v for k, v in trail.items() if k < level}
            if level > 1:  # level 1 is the title, which every chunk gets anyway
                trail[level] = match[2]
            text, page = [], line_page
        else:
            if page is None:
                page = line_page
            text.append(line)
    finish()
    return sections


# --- PDF ---------------------------------------------------------------------
# A PDF has no headings or paragraphs, only letters at positions. We use the
# size of the letters to find the headings, and turn the page into Markdown.
HEADING_SIZES = {24: "# ", 15: "## ", 12: "### "}

FACT_LABELS = {
    "Document": "id",
    "Version": "version",
    "In force from": "effective",
    "For": "audience",
    "Status": "status",
}


def read_pdf(path: Path) -> tuple[dict, list[tuple[str, int]]]:
    pages = []
    facts = {}
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            pages.append(read_page(page, facts))

    repeated = repeated_lines(pages)
    lines = []
    for number, page_lines in enumerate(pages, start=1):
        lines += [(line, number) for line in page_lines if mask_numbers(line) not in repeated]

    facts["title"] = next(line for line, _ in lines if line.startswith("# "))[2:]
    return facts, lines


def read_page(page, facts: dict) -> list[str]:
    tables = page.find_tables()
    parts = []  # (how far down the page, the text)

    for table in tables:
        rows = [[" ".join((cell or "").split()) for cell in row] for row in table.extract()]
        if rows[0][0] == "Document":  # the box with the facts, on page 1
            facts.update({FACT_LABELS[row[0]]: row[1] for row in rows if row[0] in FACT_LABELS})
        else:
            parts.append((table.bbox[1], "\n" + table_to_markdown(rows) + "\n"))

    previous_bottom = 0
    for line in page.extract_text_lines(return_chars=True):
        middle = (line["top"] + line["bottom"]) / 2
        if any(table.bbox[1] <= middle <= table.bbox[3] for table in tables):
            continue  # we have the table's text already
        size = round(line["chars"][0]["size"])
        text = HEADING_SIZES.get(size, "") + line["text"]
        # A bigger gap than between two lines means a new paragraph.
        if line["top"] - previous_bottom > size * 0.8:
            text = "\n" + text
        parts.append((line["top"], text))
        previous_bottom = line["bottom"]

    parts.sort(key=lambda part: part[0])
    return "\n".join(text for _, text in parts).splitlines()


def table_to_markdown(rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(row) + " |" for row in rows]
    lines.insert(1, "| " + " | ".join("---" for _ in rows[0]) + " |")
    return "\n".join(lines)


# "Page 2 of 5" and "Page 3 of 5" should count as the same line.
def mask_numbers(line: str) -> str:
    return re.sub(r"\d+", "0", line)


# A line that comes back on every page is a header or footer, not content.
def repeated_lines(pages: list[list[str]]) -> set[str]:
    if len(pages) < 2:
        return set()
    sets = [{mask_numbers(line) for line in page if line and line[0] != "|"} for page in pages]
    return set.intersection(*sets)
