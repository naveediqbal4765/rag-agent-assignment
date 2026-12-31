from rag.documents import PolicyLoader
from settings import DOCUMENTS

sections = PolicyLoader(DOCUMENTS / "leave-policy-2024.pdf").load()

text = "\n\n".join(f"{s.metadata['heading']}\n{s.page_content}" for s in sections)

for start in range(0, len(text), 400):
    piece = text[start:start + 400]
    print("=" * 40, f"characters {start} to {start + len(piece)}")
    print(piece)