# /// script
# requires-python = ">=3.12"
# dependencies = ["markdown", "pyyaml"]
# ///
"""Turn every Markdown file in pdf-source/ into a PDF in documents/.

Run it after changing a file in pdf-source/:  uv run build_pdfs.py
It prints with Google Chrome, so Chrome must be installed.
"""

import subprocess
import tempfile
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><title>{title}</title><style>
@page {{ size: A4; margin: 24mm 20mm 22mm;
  @top-left {{ content: "Zarqan Logistics (Pvt) Ltd"; font: 9pt Arial; color: #555; }}
  @top-right {{ content: "{id} · version {version}"; font: 9pt Arial; color: #555; }}
  @bottom-left {{ content: "{title}"; font: 9pt Arial; color: #555; }}
  @bottom-right {{ content: "Page " counter(page) " of " counter(pages); font: 9pt Arial; color: #555; }} }}
body {{ font: 10.5pt/1.5 Arial, sans-serif; color: #1a1a1a; }}
h1 {{ font-size: 24pt; margin: 0 0 6mm; }}
h2 {{ font-size: 15pt; margin: 8mm 0 2mm; break-after: avoid; }}
h3 {{ font-size: 12pt; margin: 5mm 0 1mm; break-after: avoid; }}
table {{ border-collapse: collapse; width: 100%; margin: 3mm 0; font-size: 9.5pt; }}
th, td {{ border: 1px solid #bbb; padding: 1.6mm 2.4mm; text-align: left; vertical-align: top; }}
th {{ background: #eef2f5; }} tr {{ break-inside: avoid; }}
.facts {{ margin-bottom: 8mm; }} .facts th {{ width: 32mm; }}
</style><body>{body}</body></html>"""


def build(source: Path) -> Path:
    _, header, text = source.read_text().split("---\n", 2)
    facts = yaml.safe_load(header)
    labels = {"id": "Document", "version": "Version", "effective": "In force from",
              "owner": "Owner", "audience": "For", "status": "Status"}
    rows = "".join(f"<tr><th>{label}</th><td>{facts[key]}</td></tr>" for key, label in labels.items())
    body = markdown.markdown(text, extensions=["tables", "sane_lists"])
    body = body.replace("</h1>", f'</h1><table class="facts">{rows}</table>', 1)

    target = ROOT / "documents" / f"{source.stem}.pdf"
    with tempfile.TemporaryDirectory() as folder:
        page = Path(folder) / "page.html"
        page.write_text(PAGE.format(body=body, **{k: facts[k] for k in ("title", "id", "version")}))
        subprocess.run(
            [CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer",
             f"--user-data-dir={folder}/profile", f"--print-to-pdf={target}", page.as_uri()],
            check=True, capture_output=True, timeout=90,
        )
    return target


if __name__ == "__main__":
    for source in sorted((ROOT / "pdf-source").glob("*.md")):
        print(build(source).relative_to(ROOT))
