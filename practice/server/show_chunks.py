"""Shows how a file is cut:

uv run python server/show_chunks.py leave-policy-2024.pdf
"""

import sys

from rag.chunks import make_chunks
from rag.documents import PolicyLoader
from settings import DOCUMENTS

for chunk in make_chunks(PolicyLoader(DOCUMENTS / sys.argv[1]).load()):
    print("=" * 80)
    print({name: value for name, value in chunk.metadata.items() if value is not None})
    print(chunk.page_content)
