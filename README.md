# HR assistant with RAG

The project for week 9 of the FDE Program. We build an assistant that answers employees' questions from a company's own policy documents, shows where each answer came from, and says so when the documents don't have the answer.

## The company

Zarqan Logistics is a made-up delivery company in Pakistan with about 640 staff. Its people, rules and amounts are invented for teaching. They aren't legal advice or a template for real policies.

## What's here

| Path | What's in it |
| --- | --- |
| `documents/` | 32 HR documents, 25 in Markdown and 7 in PDF: policies, guides, site rules, forms and an FAQ |
| `00-starter/` | The starting point: a chat page, and a LangChain model that knows nothing about the company |
| `01-the-problem/` | Lecture 1 finished: every document in the prompt, and what that costs |
| `02-documents-to-chunks/` | Lecture 2 finished: a LangChain loader for Markdown and PDF files, and a text splitter |
| `03-embeddings/` | Lecture 3 finished: embeddings with a cache, and a tiny search in memory |
| `04-vector-database/` | Lecture 4 finished: LangChain's `PGVectorStore`, and an import that skips what hasn't changed |
| `05-answers-with-sources/` | Lecture 5 finished: the first complete RAG, as a LangGraph graph, with sources. It still shows confidential files to everyone, on purpose. |
| `06-rag-evals/` | Lecture 6 finished: evals for the search and for the answers |
| `07-better-search/` | Lecture 7 finished: filters for access, site and status, and keyword search for codes |
| `08-rag-agent/` | Lecture 8 finished: a LangGraph agent with tools, a memory, and a pause for approval |
| `compose.yaml` | The database: Postgres with pgvector |
| `pdf-source/` | The text the PDFs are made from. Don't import it into the assistant. |
| `build_pdfs.py` | Makes the PDFs again after a change in `pdf-source/`: `uv run build_pdfs.py`. It needs Google Chrome, and its path is set for macOS. |

Two documents are marked confidential. They're made up too, and they're here so that we can teach the assistant who may see what.

## Run the assistant

Each numbered folder is a complete project. These steps run the last one.

You need [uv](https://docs.astral.sh/uv/), [Node.js](https://nodejs.org) 22.12 or newer, and Docker.

1. Copy `.env.example` to `.env`, here in the top folder, and paste in your Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).
2. Start the database: `docker compose up -d`
3. Install, read the documents into the database, and start:

   ```bash
   cd 08-rag-agent
   uv sync
   npm install
   npm run ingest
   npm run dev
   ```

   The first `npm run ingest` takes about 4 minutes on Gemini's free tier. After that, it only embeds what changed. The vectors are kept in `.embeddings/`, which all folders share, because the free tier allows only 1,000 texts a day.

4. Open http://localhost:5173 and choose who is asking. Each person has another grade, site and role, so the same question can have another answer.

Choosing a person stands in for a login. A real app must take the person from a real login, never from the page.

## Check it

| Command | What it checks |
| --- | --- |
| `npm test` | Reading, cutting, filters, and the agent with a stand-in for the model. It doesn't call Gemini. |
| `npm run eval:search` | Whether the search finds the right section |
| `npm run eval:answers` | Whether the whole answer is right. It takes several minutes on the free tier. |
