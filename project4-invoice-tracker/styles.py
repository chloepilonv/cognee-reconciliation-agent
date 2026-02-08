"""Pixel / Minecraft-inspired CSS for the Streamlit app."""

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Silkscreen:wght@400;700&family=VT323&display=swap');

/* Global — pixel aesthetic */
.stApp {
    font-family: 'VT323', monospace;
    background-color: #1a1a1a;
}

/* Hero banner */
.mc-hero {
    background: #2d2d2d;
    border: 4px solid #555;
    box-shadow: 8px 8px 0px #000;
    padding: 1.8rem 2.2rem;
    margin-bottom: 2rem;
    display: flex;
    align-items: center;
    gap: 1.8rem;
    image-rendering: pixelated;
    position: relative;
    overflow: hidden;
}
.mc-hero::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; bottom: 0;
    background:
        repeating-linear-gradient(0deg, transparent, transparent 3px, rgba(0,0,0,0.03) 3px, rgba(0,0,0,0.03) 4px),
        repeating-linear-gradient(90deg, transparent, transparent 3px, rgba(0,0,0,0.03) 3px, rgba(0,0,0,0.03) 4px);
    pointer-events: none;
}

/* Pixel envelope icon via pure CSS */
.pixel-envelope {
    width: 80px;
    height: 56px;
    position: relative;
    flex-shrink: 0;
    image-rendering: pixelated;
}
.pixel-envelope .body {
    position: absolute;
    width: 80px; height: 48px;
    bottom: 0;
    background: #5b9bd5;
    border: 4px solid #3a6ea5;
    box-shadow: 4px 4px 0 #000;
}
.pixel-envelope .flap {
    position: absolute;
    top: 0; left: 4px;
    width: 0; height: 0;
    border-left: 36px solid transparent;
    border-right: 36px solid transparent;
    border-top: 28px solid #4a8bc2;
    filter: drop-shadow(0 -2px 0 #3a6ea5);
}
.pixel-envelope .seal {
    position: absolute;
    bottom: 14px; left: 50%;
    transform: translateX(-50%);
    width: 16px; height: 16px;
    background: #e74c3c;
    border: 2px solid #c0392b;
    box-shadow: 2px 2px 0 #000;
}

.mc-title {
    font-family: 'Silkscreen', cursive;
    font-size: 1.8rem;
    font-weight: 700;
    color: #55ff55;
    margin: 0 0 0.4rem 0;
    text-shadow: 3px 3px 0px #000, -1px -1px 0px #2a7a2a;
    letter-spacing: 1px;
}
.mc-subtitle {
    font-family: 'VT323', monospace;
    font-size: 1.2rem;
    color: #aaa;
    margin: 0;
    line-height: 1.4;
}
.mc-badge {
    display: inline-block;
    background: #444;
    color: #55ff55;
    font-family: 'Silkscreen', cursive;
    font-size: 0.6rem;
    font-weight: 700;
    padding: 3px 8px;
    margin-right: 6px;
    border: 2px solid #666;
    box-shadow: 2px 2px 0px #000;
    text-transform: uppercase;
    letter-spacing: 1px;
}

/* Pixelated divider */
.mc-divider {
    height: 4px;
    background: repeating-linear-gradient(90deg, #555 0px, #555 8px, #333 8px, #333 16px);
    margin: 1.5rem 0;
    image-rendering: pixelated;
}

/* Override Streamlit text_area for pixel look */
.stApp textarea {
    font-family: 'VT323', monospace !important;
    font-size: 1.1rem !important;
    background: #1a1a1a !important;
    color: #55ff55 !important;
    border: 3px solid #555 !important;
    box-shadow: 4px 4px 0px #000 !important;
    border-radius: 0 !important;
}

/* Override button */
.stApp button[kind="primary"] {
    font-family: 'Silkscreen', cursive !important;
    font-size: 0.85rem !important;
    background: #3a7a3a !important;
    color: #fff !important;
    border: 3px solid #2a5a2a !important;
    box-shadow: 4px 4px 0px #000 !important;
    border-radius: 0 !important;
    text-transform: uppercase;
    letter-spacing: 2px;
    transition: all 0.1s;
}
.stApp button[kind="primary"]:hover {
    background: #4a9a4a !important;
    transform: translate(-1px, -1px);
    box-shadow: 5px 5px 0px #000 !important;
}
.stApp button[kind="primary"]:active {
    transform: translate(2px, 2px);
    box-shadow: 2px 2px 0px #000 !important;
}

/* Brighten all labels, captions, markdown text */
.stApp label, .stApp .stMarkdown p, .stApp .stCaption, .stApp small,
.stApp [data-testid="stWidgetLabel"] label {
    color: #ddd !important;
    font-family: 'VT323', monospace !important;
    font-size: 1.1rem !important;
}
.stApp .stSpinner > div { color: #55ff55 !important; }

/* Override selectbox */
.stApp [data-baseweb="select"] {
    font-family: 'VT323', monospace !important;
    border-radius: 0 !important;
}
.stApp [data-baseweb="select"] * {
    color: #ddd !important;
}

/* Output email card */
.mc-output {
    background: #2d2d2d;
    border: 4px solid #555;
    box-shadow: 8px 8px 0px #000;
    padding: 1.5rem;
    position: relative;
}
.mc-output::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0; bottom: 0;
    background:
        repeating-linear-gradient(0deg, transparent, transparent 3px, rgba(0,0,0,0.03) 3px, rgba(0,0,0,0.03) 4px),
        repeating-linear-gradient(90deg, transparent, transparent 3px, rgba(0,0,0,0.03) 3px, rgba(0,0,0,0.03) 4px);
    pointer-events: none;
}
.mc-output-title {
    font-family: 'Silkscreen', cursive;
    font-size: 1rem;
    color: #5b9bd5;
    margin: 0 0 1rem 0;
    text-shadow: 2px 2px 0px #000;
    display: flex;
    align-items: center;
    gap: 0.5rem;
}

/* Sentiment badge */
.sentiment-box {
    display: inline-flex;
    align-items: center;
    gap: 0.6rem;
    padding: 0.6rem 1.2rem;
    border: 3px solid #555;
    box-shadow: 4px 4px 0px #000;
    font-family: 'Silkscreen', cursive;
    font-size: 0.8rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1px;
    margin-bottom: 1rem;
}
.sentiment-angry    { background: #5c1a1a; color: #ff6b6b; border-color: #ff6b6b; }
.sentiment-frustrated { background: #5c3a1a; color: #ffaa55; border-color: #ffaa55; }
.sentiment-neutral  { background: #1a3a5c; color: #5ba8ff; border-color: #5ba8ff; }
.sentiment-urgent   { background: #5c1a4a; color: #ff55dd; border-color: #ff55dd; }
.sentiment-icon { font-size: 1.4rem; }
.sentiment-conf {
    font-family: 'VT323', monospace;
    font-size: 0.9rem;
    opacity: 0.7;
}

/* Expander pixel style */
.stApp .streamlit-expanderHeader {
    font-family: 'VT323', monospace !important;
    font-size: 1.1rem !important;
    border-radius: 0 !important;
}

/* Pixel scanlines overlay on whole page */
.scanlines {
    position: fixed;
    top: 0; left: 0; right: 0; bottom: 0;
    background: repeating-linear-gradient(
        0deg,
        transparent,
        transparent 2px,
        rgba(0, 0, 0, 0.03) 2px,
        rgba(0, 0, 0, 0.03) 4px
    );
    pointer-events: none;
    z-index: 9999;
}
</style>
"""
