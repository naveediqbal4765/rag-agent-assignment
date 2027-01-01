# HR assistant with RAG

The project for week 9 of the FDE Program. We build an assistant that answers employees' questions from a company's own policy documents, shows where each answer came from, and says so when the documents don't have the answer.

## The company

Zarqan Logistics is a made-up delivery company in Pakistan with about 640 staff. Its people, rules and amounts are invented for teaching. They aren't legal advice or a template for real policies.

## What's here

| Path | What's in it |
| --- | --- |
| `documents/` | 32 HR documents, 25 in Markdown and 7 in PDF: policies, guides, site rules, forms and an FAQ |
| `practice/` | Chapter 5: a LangGraph workflow retrieves policy chunks from Postgres and streams answers with sources. At this stage, all sample employees can retrieve confidential sample files. |
| `compose.yaml` | The database: Postgres with pgvector |
| `pdf-source/` | The text the PDFs are made from. Don't import it into the assistant. |
| `build_pdfs.py` | Makes the PDFs again after a change in `pdf-source/`: `uv run build_pdfs.py`. It needs Google Chrome, and its path is set for macOS. |

Two documents are marked confidential. They're made up too, and they're here so that we can teach the assistant who may see what.

## Run the assistant

You need [uv](https://docs.astral.sh/uv/), Python 3.14 or newer, [Node.js](https://nodejs.org) 22.12 or newer, and Docker.

1. Copy `.env.example` to `.env`, here in the top folder, and paste in your Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).
2. Start the database: `docker compose up -d`
3. Install, read the documents into the database, and start:

   ```bash
   cd practice
   uv sync
   npm install
   npm run ingest
   npm run dev
   ```

   The first `npm run ingest` may take a few minutes on Gemini's free tier. It reuses the vectors saved in `.embeddings/` and embeds only new or changed text. Run it again when the documents change.

4. Open http://localhost:5173 and choose who is asking. Each person has another grade, site and role, so the same question can have another answer.

Choosing a person stands in for a login. A real app must take the person from a real login, never from the page.

## Check it

| Command | What it checks |
| --- | --- |
| `npm test` | Document loading, chunking, and embedding behavior with a stand-in for Gemini. |
| `npm run build` | Whether the frontend builds successfully. |
