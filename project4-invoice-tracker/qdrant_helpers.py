"""Qdrant helpers — data loading, semantic search, entity search, RRF fusion, nearest neighbor, sentiment."""

import os
import uuid
import streamlit as st
from qdrant_client import QdrantClient


def get_qdrant_client():
    return QdrantClient(
        url=os.environ.get("QDRANT_URL", os.environ.get("VECTOR_DB_URL", "")),
        api_key=os.environ.get("QDRANT_API_KEY", os.environ.get("VECTOR_DB_KEY", "")),
    )


def parse_text_payload(payload):
    text = payload.get("text", "")
    if isinstance(text, dict):
        return text
    if isinstance(text, str):
        try:
            return eval(text)
        except Exception:
            return None
    return None


@st.cache_data(ttl=300, show_spinner="Loading data from Qdrant...")
def load_all_records():
    client = get_qdrant_client()
    invoices, transactions = [], []
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name="DocumentChunk_text",
            limit=250,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )
        if not points:
            break
        for p in points:
            data = parse_text_payload(p.payload)
            if data:
                if "invoice_number" in data:
                    invoices.append(data)
                elif "transaction_id" in data:
                    transactions.append(data)
        if offset is None:
            break
    return invoices, transactions


def embed_text(text: str) -> list[float]:
    """Embed a string using the Ollama nomic-embed-text model."""
    import requests as _requests
    resp = _requests.post(
        os.environ.get("EMBEDDING_ENDPOINT", "http://localhost:11434/api/embed"),
        json={"model": os.environ.get("EMBEDDING_MODEL", "nomic-embed-text:latest"), "input": [text]},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["embeddings"][0]


def qdrant_semantic_search(claim_text: str, vendor_id: int | None = None, limit: int = 10):
    """Semantic vector search on DocumentChunk_text — finds invoices/transactions
    whose content is closest to the claim text. Optionally filtered by vendor."""
    from qdrant_client import models
    client = get_qdrant_client()
    vec = embed_text(claim_text)

    query_filter = None
    if vendor_id is not None:
        query_filter = models.Filter(
            must=[models.FieldCondition(key="text", match=models.MatchText(text=f"'vendor_id': {vendor_id}"))]
        )

    results = client.query_points(
        collection_name="DocumentChunk_text",
        query=vec,
        using="text",
        limit=limit,
        with_payload=True,
        query_filter=query_filter,
    )
    parsed = []
    for pt in results.points:
        data = parse_text_payload(pt.payload)
        if data:
            parsed.append({"score": round(pt.score, 3), "id": str(pt.id), **data})
    return parsed


def qdrant_entity_search(claim_text: str, limit: int = 10):
    """Search the Entity_name collection for knowledge-graph entities
    semantically related to the claim."""
    client = get_qdrant_client()
    vec = embed_text(claim_text)
    results = client.query_points(
        collection_name="Entity_name",
        query=vec,
        using="text",
        limit=limit,
        with_payload=True,
    )
    return [{"score": round(pt.score, 3), "entity": pt.payload.get("text", "?"), "id": str(pt.id)} for pt in results.points]


def qdrant_fusion_search(claim_text: str, vendor_id: int | None = None, limit: int = 10):
    """Prefetch + RRF Fusion: combines a broad semantic search with a
    vendor-filtered semantic search, then fuses the two result sets using
    Reciprocal Rank Fusion for higher-quality ranking."""
    from qdrant_client import models
    client = get_qdrant_client()
    vec = embed_text(claim_text)

    prefetch_branches = [
        models.Prefetch(query=vec, using="text", limit=20),
    ]
    if vendor_id is not None:
        prefetch_branches.append(
            models.Prefetch(
                query=vec,
                using="text",
                limit=20,
                filter=models.Filter(
                    must=[models.FieldCondition(key="text", match=models.MatchText(text=f"'vendor_id': {vendor_id}"))]
                ),
            )
        )

    results = client.query_points(
        collection_name="DocumentChunk_text",
        prefetch=prefetch_branches,
        query=models.FusionQuery(fusion=models.Fusion.RRF),
        limit=limit,
        with_payload=True,
    )
    parsed = []
    for pt in results.points:
        data = parse_text_payload(pt.payload)
        if data:
            parsed.append({"score": round(pt.score, 3), "id": str(pt.id), **data})
    return parsed


def qdrant_find_similar(point_id: str, limit: int = 5):
    """Given a Qdrant point ID, find the most similar documents using
    the query_points API with the point as the query (nearest-neighbor lookup)."""
    client = get_qdrant_client()
    points = client.retrieve(
        collection_name="DocumentChunk_text",
        ids=[point_id],
        with_vectors=True,
    )
    if not points or not points[0].vector:
        return []
    vec = points[0].vector.get("text", []) if isinstance(points[0].vector, dict) else points[0].vector
    results = client.query_points(
        collection_name="DocumentChunk_text",
        query=vec,
        using="text",
        limit=limit + 1,
        with_payload=True,
    )
    parsed = []
    for pt in results.points:
        if str(pt.id) == point_id:
            continue
        data = parse_text_payload(pt.payload)
        if data:
            parsed.append({"score": round(pt.score, 3), "id": str(pt.id), **data})
    return parsed[:limit]


# ---------------------------------------------------------------------------
# Sentiment analysis via Qdrant — zero-shot classification with embeddings
# ---------------------------------------------------------------------------

SENTIMENT_ANCHORS = {
    "angry": [
        "I am furious, this is unacceptable and we demand immediate resolution",
        "You have failed to pay us repeatedly, this is outrageous",
        "We are extremely frustrated with your incompetence in handling payments",
        "This is the last time we tolerate your late payments, we will take legal action",
    ],
    "frustrated": [
        "We have been waiting too long for this payment, please resolve this",
        "This keeps happening, we need this fixed once and for all",
        "We are disappointed that our invoice has not been paid yet",
        "It is frustrating to have to follow up on this again",
    ],
    "neutral": [
        "Please verify the status of our recent invoice",
        "We would like to confirm the payment details for our account",
        "Could you check if transaction was processed correctly",
        "Requesting an update on the outstanding balance",
    ],
    "urgent": [
        "This payment is critically overdue and must be resolved today",
        "We need immediate payment or we will suspend deliveries",
        "This is time-sensitive, our accounts are past due",
        "Escalating this issue due to repeated non-payment",
    ],
}

SENTIMENT_COLLECTION = "Sentiment_anchors"


def ensure_sentiment_collection():
    """Create the Sentiment_anchors collection in Qdrant if it doesn't exist,
    and upsert the anchor phrase embeddings."""
    from qdrant_client import models
    client = get_qdrant_client()

    collections = [c.name for c in client.get_collections().collections]
    if SENTIMENT_COLLECTION in collections:
        return  # already exists

    # Create collection with 768d cosine vectors
    client.create_collection(
        collection_name=SENTIMENT_COLLECTION,
        vectors_config=models.VectorParams(size=768, distance=models.Distance.COSINE),
    )

    # Embed and upsert all anchor phrases
    points = []
    for sentiment, phrases in SENTIMENT_ANCHORS.items():
        for phrase in phrases:
            vec = embed_text(phrase)
            points.append(models.PointStruct(
                id=str(uuid.uuid4()),
                vector=vec,
                payload={"sentiment": sentiment, "phrase": phrase},
            ))

    client.upsert(collection_name=SENTIMENT_COLLECTION, points=points)


def qdrant_sentiment_search(claim_text: str, top_k: int = 5) -> dict:
    """Classify the sentiment of a claim by querying the Sentiment_anchors
    collection. Returns the top sentiment + score breakdown."""
    ensure_sentiment_collection()
    client = get_qdrant_client()
    vec = embed_text(claim_text)

    results = client.query_points(
        collection_name=SENTIMENT_COLLECTION,
        query=vec,
        limit=top_k,
        with_payload=True,
    )

    # Tally scores by sentiment
    scores = {}
    for pt in results.points:
        sentiment = pt.payload.get("sentiment", "neutral")
        scores.setdefault(sentiment, []).append(pt.score)

    # Average scores per sentiment, pick the best
    avg_scores = {s: round(sum(v) / len(v), 3) for s, v in scores.items()}
    top_sentiment = max(avg_scores, key=avg_scores.get)

    return {
        "sentiment": top_sentiment,
        "confidence": avg_scores[top_sentiment],
        "all_scores": avg_scores,
        "top_matches": [
            {"sentiment": pt.payload.get("sentiment"), "phrase": pt.payload.get("phrase"), "score": round(pt.score, 3)}
            for pt in results.points
        ],
    }
