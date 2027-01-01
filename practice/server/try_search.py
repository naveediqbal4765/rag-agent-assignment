"""Try the search:

uv run python server/try_search.py "Can I keep my unused holidays?"
"""

import sys

from rag.search import search

for chunk in search(sys.argv[1]):
    labels = chunk.metadata
    print(f"{labels['title']} v{labels['version']}: {labels['heading']}")
