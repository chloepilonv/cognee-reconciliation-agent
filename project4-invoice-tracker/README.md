# Project 4: Invoice Payment Tracker

Streamlit dashboard that tracks unpaid and late invoices.

**Stack:** Qdrant (Scroll API + vector search) + Cognee (knowledge graph traversal) + OpenAI/Ollama (LLM reasoning)

## Run

Must run from the **root venv** (where `setup.py` imported the cognee knowledge graph):

```bash
cd /path/to/ai-memory-hackathon
.venv/bin/python -m streamlit run project4-invoice-tracker/app.py
```

Do **not** run from `project4-invoice-tracker/.venv` — the cognee graph database lives in the root `.venv`.

## Features

- **Unpaid Invoices** — invoices with no matching transaction (Qdrant Scroll API)
- **Late Payments** — invoices paid after due date, with vendor breakdown and days-late stats
- **Investigate with Cognee** — natural language Q&A using Qdrant vector search + cognee knowledge graph + LLM

## Config

Copy `.env.example` to the root `.env` and fill in:
- `QDRANT_URL` / `QDRANT_API_KEY` — required
- `OPENAI_API_KEY` — optional, falls back to local Ollama
