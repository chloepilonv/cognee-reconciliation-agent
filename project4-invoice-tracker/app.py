"""
Project 4: Invoice Reconciliation Agent
Paste a vendor claim → retrieves evidence via Qdrant + Cognee → drafts an email reply.
"""

import os
import re
import resource

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

# ---------------------------------------------------------------------------
# Environment config (must run before any cognee / qdrant imports)
# ---------------------------------------------------------------------------

# Qdrant as vector store
os.environ["VECTOR_DB_PROVIDER"] = "qdrant"
os.environ.setdefault("VECTOR_DB_URL", os.getenv("QDRANT_URL", ""))
os.environ.setdefault("VECTOR_DB_KEY", os.getenv("QDRANT_API_KEY", ""))

# LLM — OpenAI if available, else Ollama
if os.getenv("OPENAI_API_KEY"):
    os.environ["LLM_API_KEY"] = os.getenv("OPENAI_API_KEY", "")
    os.environ["LLM_PROVIDER"] = "openai"
    os.environ["LLM_MODEL"] = "gpt-4o"
else:
    os.environ["LLM_API_KEY"] = "."
    os.environ["LLM_PROVIDER"] = "ollama"
    os.environ["LLM_MODEL"] = "cognee-distillabs-model-gguf-quantized"
    os.environ["LLM_ENDPOINT"] = "http://localhost:11434/v1"
os.environ["LLM_MAX_TOKENS"] = "16384"

# Embedding — always Ollama to match existing Qdrant vectors
os.environ["EMBEDDING_PROVIDER"] = "ollama"
os.environ["EMBEDDING_MODEL"] = "nomic-embed-text:latest"
os.environ["EMBEDDING_ENDPOINT"] = "http://localhost:11434/api/embed"
os.environ["EMBEDDING_DIMENSIONS"] = "768"
os.environ["HUGGINGFACE_TOKENIZER"] = "nomic-ai/nomic-embed-text-v1.5"

# Register Qdrant adapter BEFORE importing cognee modules
import cognee_community_vector_adapter_qdrant.register  # noqa: E402

import streamlit as st  # noqa: E402

from styles import CUSTOM_CSS  # noqa: E402
from qdrant_helpers import (  # noqa: E402
    load_all_records,
    qdrant_semantic_search,
    qdrant_entity_search,
    qdrant_fusion_search,
    qdrant_find_similar,
    qdrant_sentiment_search,
)
from analysis import analyze_payments  # noqa: E402
from cognee_helpers import ask_cognee_sync  # noqa: E402


# ---------------------------------------------------------------------------
# Evidence builder
# ---------------------------------------------------------------------------

def build_evidence(claim, claim_vid, invoices, transactions, unpaid, late,
                   semantic_hits, entity_hits, fusion_hits, similar_hits):
    """Assemble all retrieved data into a text block for the LLM."""
    relevant_invoices = [inv for inv in invoices if not claim_vid or inv.get("vendor_id") == claim_vid]
    relevant_txs = [tx for tx in transactions if not claim_vid or tx.get("vendor_id") == claim_vid]
    relevant_unpaid = [u for u in unpaid if not claim_vid or u["vendor_id"] == claim_vid]
    relevant_late = [l for l in late if not claim_vid or l["vendor_id"] == claim_vid]

    lines = [
        f"CLAIM: {claim}",
        f"Vendor filter: {'Vendor ' + str(claim_vid) if claim_vid else 'all vendors'}",
        f"Local records: {len(relevant_invoices)} invoices, {len(relevant_txs)} transactions",
        f"Unpaid: {len(relevant_unpaid)}, Late: {len(relevant_late)}",
    ]

    if relevant_unpaid:
        lines.append("\nUNPAID INVOICES:")
        for u in relevant_unpaid:
            lines.append(f"  - {u['invoice']}: ${u['total']:,.2f}, dated {u['date']}, due {u['due_date']}")

    if relevant_late:
        lines.append("\nLATE PAYMENTS:")
        for l in relevant_late:
            lines.append(f"  - {l['invoice']}: ${l['total']:,.2f}, due {l['due_date']}, paid {l['paid_date']} ({l['days_late']} days late), TX {l['tx_id']}")

    lines.append("\nQDRANT SEMANTIC SEARCH (top matches by vector similarity):")
    for h in semantic_hits[:5]:
        inv_or_tx = h.get("invoice_number", h.get("transaction_id", "?"))
        amt = float(h.get("total", h.get("amount", 0)))
        lines.append(f"  - {inv_or_tx} (score={h['score']}, vendor={h.get('vendor_id','?')}, ${amt:,.2f})")

    lines.append("\nQDRANT ENTITY SEARCH (knowledge graph entities):")
    for e in entity_hits[:7]:
        lines.append(f"  - {e['entity']} (score={e['score']})")

    lines.append("\nQDRANT RRF FUSION (broad + vendor-filtered ranking):")
    for h in fusion_hits[:5]:
        inv_or_tx = h.get("invoice_number", h.get("transaction_id", "?"))
        amt = float(h.get("total", h.get("amount", 0)))
        lines.append(f"  - {inv_or_tx} (rrf_score={h['score']}, vendor={h.get('vendor_id','?')}, ${amt:,.2f})")

    if similar_hits:
        lines.append("\nSIMILAR DOCUMENTS (nearest neighbors):")
        for h in similar_hits:
            inv_or_tx = h.get("invoice_number", h.get("transaction_id", "?"))
            lines.append(f"  - {inv_or_tx} (score={h['score']}, vendor={h.get('vendor_id','?')})")

    lines.append("\nLINE ITEMS FROM TOP MATCHES:")
    item_count = 0
    for h in semantic_hits[:5]:
        raw_items = h.get("items", [])
        if isinstance(raw_items, str):
            try:
                raw_items = eval(raw_items)
            except Exception:
                raw_items = []
        for item in (raw_items or []):
            if isinstance(item, str):
                continue
            lines.append(f"  - {h.get('invoice_number','?')}: {item.get('product','?')} (SKU {item.get('sku','?')}, qty {item.get('qty','?')}, ${float(item.get('price', 0)):,.2f} ea)")
            item_count += 1
            if item_count >= 15:
                break
        if item_count >= 15:
            break

    return "\n".join(lines)


def build_params_text(claim_vid, semantic_hits, entity_hits, fusion_hits,
                      similar_hits, invoices, transactions):
    """Build the Qdrant parameters summary for the evidence expander."""
    return (
        "COLLECTIONS\n"
        "  DocumentChunk_text: 2,000 points | named vector 'text' | 768d | cosine\n"
        "  Entity_name:        8,816 points | named vector 'text' | 768d | cosine\n"
        "\nEMBEDDING\n"
        "  Model:     nomic-embed-text:latest (Ollama)\n"
        "  Endpoint:  http://localhost:11434/api/embed\n"
        "  Dims:      768\n"
        "\nSEARCH 1 — SEMANTIC (query_points)\n"
        "  Collection:  DocumentChunk_text\n"
        "  top_k:       10\n"
        "  Vector:      named 'text'\n"
        f"  Filter:      {'MatchText vendor_id=' + str(claim_vid) if claim_vid else 'none'}\n"
        f"  Results:     {len(semantic_hits)} hits\n"
        "\nSEARCH 2 — ENTITY (query_points)\n"
        "  Collection:  Entity_name\n"
        "  top_k:       10\n"
        "  Filter:      none\n"
        f"  Results:     {len(entity_hits)} hits\n"
        "\nSEARCH 3 — RRF FUSION (prefetch + query_points)\n"
        "  Collection:  DocumentChunk_text\n"
        "  Prefetch 1:  broad semantic, limit=20\n"
        f"  Prefetch 2:  {'vendor_id=' + str(claim_vid) + ' filter, limit=20' if claim_vid else 'skipped (no vendor)'}\n"
        "  Fusion:      Reciprocal Rank Fusion (RRF)\n"
        "  top_k:       10\n"
        f"  Results:     {len(fusion_hits)} hits\n"
        "\nSEARCH 4 — NEAREST NEIGHBOR (retrieve + query_points)\n"
        "  Source:      top fusion result vector\n"
        "  top_k:       5 (+1 self-exclusion)\n"
        f"  Results:     {len(similar_hits)} hits\n"
        "\nSEARCH 5 — SENTIMENT (query_points)\n"
        "  Collection:  Sentiment_anchors\n"
        "  Vectors:     768d cosine (nomic-embed-text)\n"
        "  Anchors:     4 sentiments × 4 phrases = 16 points\n"
        "  top_k:       5\n"
        "  Method:      avg score per sentiment, pick highest\n"
        "\nDATA LOAD — SCROLL API\n"
        "  Page size:   250 per scroll\n"
        f"  Total:       {len(invoices)} invoices + {len(transactions)} transactions\n"
        "\nCOGNEE / LLM\n"
        "  Retriever:   GraphCompletionRetrieverWithUserPrompt\n"
        "  top_k:       25\n"
        f"  LLM:         {os.environ.get('LLM_MODEL', '?')} ({os.environ.get('LLM_PROVIDER', '?')})\n"
        f"  Max tokens:  {os.environ.get('LLM_MAX_TOKENS', '?')}\n"
        "\nEVIDENCE CAPS (fed to LLM)\n"
        "  Semantic hits:  top 5\n"
        "  Entity hits:    top 7\n"
        "  Fusion hits:    top 5\n"
        "  Similar docs:   up to 5\n"
        "  Line items:     max 15\n"
    )


# ---------------------------------------------------------------------------
# Streamlit UI
# ---------------------------------------------------------------------------

SCENARIOS = [
    "(write your own)",
    'Vendor 2 says: "You still owe us for the monitors we shipped in January."',
    'Vendor 5 claims: "We were paid $3,500 but our invoice was for $4,200."',
    'Vendor 3 says: "We never received payment for the laptop order."',
    'Finance asks: "Did we accidentally pay Vendor 7 twice for the same invoice?"',
    'Vendor 15 says: "You always pay us late — we want better terms."',
]

RECON_PROMPT_TEMPLATE = (
    "You are an accounts-payable reconciliation agent. A vendor or auditor "
    "has made the following claim. You have been given EVIDENCE from multiple "
    "sources: local invoice/transaction records, Qdrant semantic vector search, "
    "knowledge graph entity matches, RRF-fused search results, and nearest-neighbor documents.\n\n"
    "Your task: write a professional email reply to the vendor/auditor.\n\n"
    "The vendor's sentiment has been detected as: {sentiment} (confidence: {confidence:.0%}).\n"
    "Adapt your tone accordingly:\n"
    "- angry: be empathetic, apologetic, and de-escalating\n"
    "- frustrated: acknowledge the inconvenience, be reassuring\n"
    "- neutral: be straightforward and factual\n"
    "- urgent: prioritize speed, state immediate next steps\n\n"
    "The email must:\n"
    "- Address their specific claim directly\n"
    "- Reference specific invoice numbers, amounts, dates, and transaction IDs from the evidence\n"
    "- State clearly whether their claim is confirmed, disputed, or partially confirmed\n"
    "- Match the tone guidance above based on detected sentiment\n"
    "- Be concise, polite, and actionable\n"
    "- Start with a Subject: line, then the email body\n\n"
    "--- EVIDENCE ---\n{evidence}\n\n"
    "--- CLAIM ---\n{claim}"
)


def main():
    st.set_page_config(page_title="Invoice Reconciliation Agent", page_icon="✉️", layout="wide")
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    st.markdown('<div class="scanlines"></div>', unsafe_allow_html=True)

    # --- Hero header ---
    st.markdown("""
    <div class="mc-hero">
        <div class="pixel-envelope">
            <div class="flap"></div>
            <div class="body"></div>
            <div class="seal"></div>
        </div>
        <div>
            <h1 class="mc-title">Invoice Reconciliation Agent</h1>
            <p class="mc-subtitle">
                <span class="mc-badge">Qdrant</span>
                <span class="mc-badge">Cognee</span>
                <span class="mc-badge">LLM</span>
                <br/>
                Paste a vendor claim. The agent retrieves all evidence and
                crafts an email reply for you to copy &amp; send.
            </p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # --- Load data ---
    invoices, transactions = load_all_records()
    unpaid, late, _on_time = analyze_payments(invoices, transactions)

    # --- Input ---
    scenario = st.selectbox("Pick an example or write your own", SCENARIOS)
    claim = st.text_area(
        "Vendor claim / accusation",
        value="" if scenario == SCENARIOS[0] else scenario,
        height=80,
        placeholder='e.g. "Vendor 6 says we owe them $2,100 for RAM modules delivered in March"',
    )

    if st.button("Generate Email Response", disabled=not claim, type="primary"):
        vid_match = re.search(r"[Vv]endor\s*(\d+)", claim)
        claim_vid = int(vid_match.group(1)) if vid_match else None

        # Retrieve evidence
        with st.spinner("Retrieving invoices, transactions & knowledge graph data..."):
            semantic_hits = qdrant_semantic_search(claim, vendor_id=claim_vid, limit=10)
            entity_hits = qdrant_entity_search(claim, limit=10)
            fusion_hits = qdrant_fusion_search(claim, vendor_id=claim_vid, limit=10)
            similar_hits = qdrant_find_similar(fusion_hits[0]["id"], limit=5) if fusion_hits else []
            sentiment = qdrant_sentiment_search(claim)

        evidence_context = build_evidence(
            claim, claim_vid, invoices, transactions, unpaid, late,
            semantic_hits, entity_hits, fusion_hits, similar_hits,
        )

        # Sentiment badge
        sentiment_icons = {"angry": "😡", "frustrated": "😤", "neutral": "🔵", "urgent": "🚨"}
        s_label = sentiment["sentiment"]
        s_icon = sentiment_icons.get(s_label, "❓")
        s_conf = sentiment["confidence"]
        st.markdown(
            f'<div class="sentiment-box sentiment-{s_label}">'
            f'<span class="sentiment-icon">{s_icon}</span> {s_label}'
            f'<span class="sentiment-conf">{s_conf:.0%}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

        # LLM call via Cognee
        with st.spinner("Drafting email response via Cognee knowledge graph + LLM..."):
            prompt = RECON_PROMPT_TEMPLATE.format(
                evidence=evidence_context, claim=claim,
                sentiment=sentiment["sentiment"], confidence=sentiment["confidence"],
            )
            email_response = ask_cognee_sync(prompt)

        # --- Output ---
        st.markdown('<div class="mc-divider"></div>', unsafe_allow_html=True)
        st.markdown("""
        <div class="mc-output">
            <div class="mc-output-title">✉️ GENERATED EMAIL REPLY</div>
        </div>
        """, unsafe_allow_html=True)
        st.text_area("", value=email_response, height=300, key="email_reply")

        with st.expander("📦 View retrieved evidence & Qdrant parameters"):
            st.markdown("**Qdrant Search Parameters**")
            st.code(build_params_text(
                claim_vid, semantic_hits, entity_hits, fusion_hits,
                similar_hits, invoices, transactions,
            ), language="text")
            st.markdown("**Retrieved Evidence**")
            st.code(evidence_context, language="text")


if __name__ == "__main__":
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    resource.setrlimit(resource.RLIMIT_NOFILE, (min(10000, hard), hard))
    main()
