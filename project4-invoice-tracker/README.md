# Invoice Reconciliation Agent

Streamlit app that takes a vendor claim, retrieves evidence via 5 Qdrant search strategies + Cognee knowledge graph, classifies sentiment, and drafts an email reply.

## Run

Must run from the **root venv** (the cognee graph database lives there):

```bash
cd /path/to/cognee-reconciliation-agent
.venv/bin/python -m streamlit run project4-invoice-tracker/app.py
```

## Files

| File | What it does |
|---|---|
| `app.py` | Streamlit UI, evidence builder, LLM prompt |
| `qdrant_helpers.py` | Qdrant client, 5 search methods, sentiment analysis |
| `cognee_helpers.py` | Cognee knowledge graph retriever |
| `analysis.py` | Unpaid/late invoice detection |
| `styles.py` | Pixel/Minecraft CSS theme |

## Config

Copy `.env.example` to the root `.env` and fill in:
- `QDRANT_URL` / `QDRANT_API_KEY` — required
- `OPENAI_API_KEY` — optional, falls back to local Ollama
