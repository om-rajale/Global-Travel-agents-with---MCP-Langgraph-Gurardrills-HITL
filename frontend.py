import os
import time
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components
from langchain_core.messages import HumanMessage, AIMessage

# Load .env from THIS file's folder before importing the backend, so GROQ_API_KEY
# is always found no matter which directory `streamlit run` was launched from.
from pathlib import Path as _Path
from dotenv import load_dotenv as _load_dotenv
_load_dotenv(dotenv_path=_Path(__file__).resolve().parent / ".env", override=True)

from main import app
from guardrails import validate_user_input

# ══════════════════════════════════════════════════════════════════════════
#  PAGE CONFIG
# ══════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Wanderly · AI Travel Studio",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ══════════════════════════════════════════════════════════════════════════
#  PREMIUM STYLING & DESIGN TOKENS
# ══════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=Playfair+Display:ital,wght@0,600;0,700;1,600&display=swap');

:root {
    --coral: #ff6b4a;
    --coral-deep: #e84c2a;
    --gold: #f6c050;
    --teal: #1cd4a5;
    --teal-glow: rgba(28, 212, 165, 0.18);
    --bg-dark: #0c1017;
    --card-bg: #141b26;
    --card-border: rgba(255, 255, 255, 0.08);
    --text-muted: #94a3b8;
    --text-pure: #f8fafc;
}

html, body, .stApp {
    font-family: 'Plus Jakarta Sans', sans-serif;
    background-color: var(--bg-dark);
    color: var(--text-pure);
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    max-width: 1240px;
}

/* ── Hero Banner ── */
.hero-box {
    position: relative;
    border-radius: 24px;
    background: linear-gradient(135deg, rgba(255, 107, 74, 0.12) 0%, rgba(20, 27, 38, 0.95) 45%, rgba(28, 212, 165, 0.1) 100%);
    border: 1px solid var(--card-border);
    padding: 2.4rem 2.8rem;
    margin-bottom: 1.8rem;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
}
.hero-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    background: rgba(28, 212, 165, 0.12);
    border: 1px solid rgba(28, 212, 165, 0.35);
    color: var(--teal);
    font-size: 0.75rem;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    padding: 0.35rem 0.9rem;
    border-radius: 999px;
    margin-bottom: 0.9rem;
}
.hero-h1 {
    font-family: 'Playfair Display', serif;
    font-size: 2.8rem;
    line-height: 1.15;
    margin: 0 0 0.6rem;
    background: linear-gradient(110deg, #ffffff 40%, var(--gold) 100%);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
}
.hero-p {
    color: var(--text-muted);
    font-size: 1.05rem;
    max-width: 680px;
    margin-bottom: 0;
    line-height: 1.6;
}

/* ── Panels ── */
.panel-card {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: 20px;
    padding: 1.6rem 1.8rem;
    margin-bottom: 1.4rem;
}
.panel-title {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    font-size: 0.8rem;
    font-weight: 800;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--coral);
    margin-bottom: 1rem;
}

/* ── Crisp Thinking Accordion ── */
.thinking-box {
    background: rgba(15, 23, 42, 0.7);
    border-left: 3px solid var(--teal);
    border-radius: 12px;
    padding: 1rem 1.25rem;
    margin: 0.8rem 0;
    font-size: 0.9rem;
    line-height: 1.6;
}
.thinking-title {
    font-weight: 700;
    color: var(--teal);
    font-size: 0.82rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin-bottom: 0.5rem;
    display: flex;
    align-items: center;
    gap: 0.4rem;
}

/* ── Destination Quick Cards ── */
.dest-card {
    border-radius: 14px;
    overflow: hidden;
    height: 100px;
    position: relative;
    border: 1px solid var(--card-border);
    transition: transform 0.2s ease, border-color 0.2s ease;
}
.dest-card:hover {
    transform: translateY(-3px);
    border-color: var(--coral);
}
.dest-card img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    filter: brightness(0.5);
}
.dest-card .tag {
    position: absolute;
    bottom: 8px;
    left: 0;
    right: 0;
    text-align: center;
    font-weight: 700;
    font-size: 0.85rem;
    color: #fff;
    text-shadow: 0 2px 4px rgba(0,0,0,0.8);
}

/* ── Guardrail Pill ── */
.guardrail-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.78rem;
    font-weight: 600;
    padding: 0.25rem 0.75rem;
    border-radius: 8px;
    margin-bottom: 0.8rem;
}
.guardrail-pill.safe {
    background: rgba(28, 212, 165, 0.12);
    border: 1px solid rgba(28, 212, 165, 0.3);
    color: var(--teal);
}
.guardrail-pill.warn {
    background: rgba(255, 107, 74, 0.12);
    border: 1px solid rgba(255, 107, 74, 0.3);
    color: var(--coral);
}

/* ── Chat Messages ── */
.stChatMessage {
    background-color: var(--card-bg) !important;
    border: 1px solid var(--card-border) !important;
    border-radius: 16px !important;
    padding: 1rem 1.25rem !important;
    margin-bottom: 0.8rem !important;
}

/* ── Primary Action Buttons ── */
div[data-testid="stButton"] button[kind="primary"] {
    background: linear-gradient(120deg, var(--coral) 0%, var(--coral-deep) 100%) !important;
    color: white !important;
    font-weight: 700 !important;
    border: none !important;
    border-radius: 12px !important;
    padding: 0.8rem 1.8rem !important;
    box-shadow: 0 4px 18px rgba(232, 76, 42, 0.35) !important;
    transition: transform 0.2s ease !important;
}
div[data-testid="stButton"] button[kind="primary"]:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 24px rgba(232, 76, 42, 0.5) !important;
}

/* ── Metrics ── */
.metric-tile {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: 14px;
    padding: 1rem;
    text-align: center;
}
.metric-num { font-size: 1.8rem; font-weight: 800; color: var(--gold); }
.metric-lbl { font-size: 0.75rem; text-transform: uppercase; color: var(--text-muted); letter-spacing: 0.1em; }
/* ── Vertical Workflow Timeline ── */
.v-timeline {
    position: relative;
    padding: 0.6rem 0 0.4rem 0.2rem;
    display: flex;
    flex-direction: column;
}
.v-step {
    display: flex;
    gap: 1.1rem;
    position: relative;
}
.v-spine {
    display: flex;
    flex-direction: column;
    align-items: center;
    width: 32px;
    flex-shrink: 0;
}
.v-node {
    width: 30px;
    height: 30px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.78rem;
    font-weight: 800;
    z-index: 2;
    transition: all 0.35s cubic-bezier(0.16, 1, 0.3, 1);
}
.v-node.completed {
    background: rgba(28, 212, 165, 0.18);
    border: 2px solid var(--teal);
    color: var(--teal);
    box-shadow: 0 0 14px rgba(28, 212, 165, 0.4);
}
.v-node.active {
    background: rgba(246, 192, 80, 0.2);
    border: 2px solid var(--gold);
    color: var(--gold);
    box-shadow: 0 0 18px rgba(246, 192, 80, 0.55);
    animation: v-pulse 1.8s infinite;
}
.v-node.pending {
    background: rgba(255, 255, 255, 0.03);
    border: 2px solid rgba(255, 255, 255, 0.12);
    color: #64748b;
}
.v-line {
    width: 2px;
    flex-grow: 1;
    min-height: 28px;
    margin: 4px 0;
    transition: all 0.4s ease;
}
.v-line.completed {
    background: linear-gradient(180deg, var(--teal) 0%, rgba(28, 212, 165, 0.6) 100%);
    box-shadow: 0 0 6px rgba(28, 212, 165, 0.25);
}
.v-line.active {
    background: linear-gradient(180deg, var(--gold) 0%, rgba(246, 192, 80, 0.2) 100%);
    box-shadow: 0 0 8px rgba(246, 192, 80, 0.35);
}
.v-line.pending {
    background: transparent;
    border-left: 2px dashed rgba(255, 255, 255, 0.12);
    width: 0;
}
@keyframes v-pulse {
    0% { transform: scale(0.96); box-shadow: 0 0 0 0 rgba(246, 192, 80, 0.5); }
    70% { transform: scale(1.05); box-shadow: 0 0 0 8px rgba(246, 192, 80, 0); }
    100% { transform: scale(0.96); box-shadow: 0 0 0 0 rgba(246, 192, 80, 0); }
}
.v-content {
    flex-grow: 1;
    padding-bottom: 1.2rem;
}
.v-step-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.5rem;
    flex-wrap: wrap;
    gap: 0.4rem;
}
.v-step-title {
    font-size: 0.92rem;
    font-weight: 800;
    color: #f8fafc;
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
}
.v-step-title.pending {
    color: #64748b;
    font-weight: 600;
}
.v-badge-done {
    background: rgba(28, 212, 165, 0.12);
    border: 1px solid rgba(28, 212, 165, 0.35);
    color: var(--teal);
    font-size: 0.7rem;
    font-weight: 700;
    padding: 0.2rem 0.55rem;
    border-radius: 6px;
}
.v-badge-active {
    background: rgba(246, 192, 80, 0.15);
    border: 1px solid rgba(246, 192, 80, 0.5);
    color: var(--gold);
    font-size: 0.7rem;
    font-weight: 700;
    padding: 0.2rem 0.55rem;
    border-radius: 6px;
    letter-spacing: 0.05em;
    animation: v-pulse 1.8s infinite;
}
.v-badge-pending {
    background: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.08);
    color: #64748b;
    font-size: 0.7rem;
    font-weight: 600;
    padding: 0.2rem 0.5rem;
    border-radius: 6px;
}
.v-pending-hint {
    font-size: 0.78rem;
    color: #475569;
    font-style: italic;
    margin-top: 0.2rem;
}

/* ── Sleek Agent Execution Cards ── */
.agent-exec-card {
    background: linear-gradient(135deg, rgba(20, 27, 38, 0.95) 0%, rgba(15, 23, 42, 0.88) 100%);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-left: 4px solid var(--teal);
    border-radius: 14px;
    padding: 1.1rem 1.3rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.25);
    animation: fadeIn 0.3s ease;
}
@keyframes fadeIn {
    from { opacity: 0; transform: translateY(6px); }
    to { opacity: 1; transform: translateY(0); }
}
.agent-exec-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.55rem;
    flex-wrap: wrap;
    gap: 0.4rem;
}
.agent-exec-title {
    font-size: 0.92rem;
    font-weight: 800;
    color: #f8fafc;
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
}
.exec-badges-wrap {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
}
.tool-badge {
    background: rgba(255, 107, 74, 0.12);
    border: 1px solid rgba(255, 107, 74, 0.32);
    color: var(--coral);
    font-size: 0.7rem;
    font-weight: 700;
    padding: 0.2rem 0.55rem;
    border-radius: 6px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}
.status-badge-done {
    background: rgba(28, 212, 165, 0.12);
    border: 1px solid rgba(28, 212, 165, 0.32);
    color: var(--teal);
    font-size: 0.7rem;
    font-weight: 700;
    padding: 0.2rem 0.55rem;
    border-radius: 6px;
}
.agent-search-action {
    font-size: 0.8rem;
    color: #cbd5e1;
    background: rgba(255, 255, 255, 0.035);
    padding: 0.4rem 0.75rem;
    border-radius: 8px;
    margin-bottom: 0.75rem;
    border-left: 2px solid var(--gold);
    display: flex;
    align-items: center;
    gap: 0.4rem;
}
.bullet-list {
    margin: 0.3rem 0 0.75rem 0;
    padding-left: 0;
    list-style: none;
}
.bullet-item {
    position: relative;
    padding-left: 1.35rem;
    font-size: 0.84rem;
    color: #e2e8f0;
    line-height: 1.5;
    margin-bottom: 0.3rem;
}
.bullet-item::before {
    content: "✦";
    position: absolute;
    left: 0;
    color: var(--teal);
    font-size: 0.8rem;
    font-weight: bold;
}
.thinking-callout {
    background: rgba(12, 16, 23, 0.95);
    border-radius: 10px;
    padding: 0.75rem 0.95rem;
    border-left: 3px solid var(--gold);
    font-size: 0.82rem;
    color: #cbd5e1;
    line-height: 1.55;
    margin-top: 0.5rem;
}
.thinking-label {
    color: var(--gold);
    font-weight: 800;
    font-size: 0.74rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 0.35rem;
    display: flex;
    align-items: center;
    gap: 0.35rem;
}
.thinking-body {
    white-space: pre-line;
}

/* ── Fetched Tool Data Inspector Box ── */
.fetched-data-box {
    background: rgba(8, 12, 18, 0.92);
    border: 1px solid rgba(28, 212, 165, 0.28);
    border-radius: 10px;
    padding: 0.7rem 0.9rem;
    margin: 0.55rem 0 0.75rem 0;
}
.fetched-data-label {
    color: var(--teal);
    font-weight: 800;
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 0.35rem;
    display: flex;
    align-items: center;
    gap: 0.35rem;
}
.fetched-data-content {
    margin: 0;
    white-space: pre-wrap;
    word-break: break-word;
    font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
    font-size: 0.76rem;
    color: #6ee7b7;
    max-height: 120px;
    overflow-y: auto;
    background: transparent;
    border: none;
    padding: 0;
}

/* ── Active Queries Strip ── */
.agent-queries-wrap {
    display: flex;
    flex-wrap: wrap;
    gap: 0.35rem;
    margin-bottom: 0.55rem;
}
.query-tag {
    background: rgba(246, 192, 80, 0.08);
    border: 1px solid rgba(246, 192, 80, 0.25);
    color: #fde047;
    font-size: 0.7rem;
    font-family: monospace;
    padding: 0.15rem 0.5rem;
    border-radius: 6px;
}

/* ── Live Pulse Running Card ── */
.running-agent-box {
    background: linear-gradient(135deg, rgba(246, 192, 80, 0.08) 0%, rgba(20, 27, 38, 0.98) 100%);
    border: 1px solid rgba(246, 192, 80, 0.45);
    border-radius: 14px;
    padding: 1.1rem 1.3rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 4px 20px rgba(246, 192, 80, 0.1);
}
.running-agent-top {
    display: flex;
    align-items: center;
    gap: 0.85rem;
    margin-bottom: 0.6rem;
}
.running-agent-details {
    background: rgba(12, 16, 23, 0.85);
    border-radius: 8px;
    padding: 0.55rem 0.8rem;
    border-left: 2px solid var(--gold);
    font-size: 0.78rem;
    color: #e2e8f0;
    line-height: 1.45;
}
.radar-spinner {
    width: 24px;
    height: 24px;
    border: 3px solid rgba(246, 192, 80, 0.2);
    border-top-color: var(--gold);
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
    flex-shrink: 0;
}
@keyframes spin {
    to { transform: rotate(360deg); }
}

/* ── Sidebar: warm travel-sunset → teal gradient ── */
[data-testid="stSidebar"] {
    background:
        linear-gradient(180deg,
            rgba(255, 107, 74, 0.18) 0%,
            rgba(246, 192, 80, 0.08) 24%,
            rgba(12, 16, 23, 0.35) 55%,
            rgba(28, 212, 165, 0.16) 100%),
        #0c1017 !important;
    border-right: 1px solid rgba(246, 192, 80, 0.16);
}
[data-testid="stSidebar"] > div:first-child { backdrop-filter: blur(6px); }
[data-testid="stSidebar"] hr { border-color: rgba(246, 192, 80, 0.18); }

/* ── Route Explorer globe frame ── */
.globe-wrap {
    border: 1px solid rgba(246, 192, 80, 0.18);
    border-radius: 20px;
    background: radial-gradient(120% 90% at 50% 0%, rgba(28,212,165,0.08), rgba(12,16,23,0.6) 70%);
    padding: 0.4rem 0.6rem 0.2rem;
    margin-bottom: 0.4rem;
}

/* ── Continuously-moving travel / nature photo ribbon ── */
.tmarquee { position: relative; overflow: hidden; border-radius: 18px;
    border: 1px solid rgba(246,192,80,0.16); margin: 0.2rem 0 1.1rem;
    -webkit-mask-image: linear-gradient(90deg, transparent, #000 7%, #000 93%, transparent);
            mask-image: linear-gradient(90deg, transparent, #000 7%, #000 93%, transparent); }
.tmarquee-track { display: flex; width: max-content; gap: 14px; padding: 10px;
    animation: tscroll 42s linear infinite; }
.tmarquee:hover .tmarquee-track { animation-play-state: paused; }
.tmarquee .tcard { position: relative; width: 236px; height: 130px; border-radius: 14px;
    background-size: cover; background-position: center; flex: 0 0 auto;
    box-shadow: 0 10px 26px -14px rgba(0,0,0,0.85); border: 1px solid rgba(255,255,255,0.08); }
.tmarquee .tcard::before { content: ""; position: absolute; inset: 0; border-radius: 14px;
    background: linear-gradient(180deg, transparent 45%, rgba(0,0,0,0.55)); }
.tmarquee .tcard::after { content: attr(data-label); position: absolute; left: 10px; bottom: 8px;
    color: #fff; font-weight: 700; font-size: 0.82rem; text-shadow: 0 2px 10px rgba(0,0,0,0.9); }
@keyframes tscroll { from { transform: translateX(0); } to { transform: translateX(-50%); } }
.tmarquee.mini { margin: 0.4rem 0 0.2rem; border-radius: 12px; }
.tmarquee.mini .tmarquee-track { animation-duration: 28s; gap: 8px; padding: 6px; }
.tmarquee.mini .tcard { width: 116px; height: 64px; border-radius: 10px; }
.tmarquee.mini .tcard::after { font-size: 0.6rem; left: 6px; bottom: 5px; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════
#  UI RENDERING HELPERS: VERTICAL TIMELINE & SMOOTH REVEAL
# ══════════════════════════════════════════════════════════════════════════
def clean_html(html_str: str) -> str:
    """Strips leading/trailing whitespace from each line so Markdown never treats HTML as indented code blocks."""
    return "\n".join(line.strip() for line in html_str.splitlines() if line.strip())


DOSSIER_BADGE_HTML = clean_html("""
<div style="margin: 1.2rem 0 0.8rem 0; padding: 0.5rem 0.9rem; border-radius: 10px; background: rgba(28, 212, 165, 0.08); border: 1px solid rgba(28, 212, 165, 0.25); display: inline-flex; align-items: center; gap: 0.5rem;">
    <span style="color:#1cd4a5; font-size:1rem;">🧭</span>
    <span style="font-weight:700; font-size:0.8rem; color:#f8fafc; text-transform:uppercase; letter-spacing:0.08em;">Synthesized Travel Dossier</span>
</div>
""")


def smooth_stream_generator(text: str):
    """Yields text smoothly with typewriter pacing for a graceful output reveal."""
    words = text.split(" ")
    for idx, word in enumerate(words):
        yield word + (" " if idx < len(words) - 1 else "")
        time.sleep(0.008)


def render_agent_card_html(exec_data: dict) -> str:
    agent_name = exec_data.get("agent_name", "Autonomous Agent")
    icon = exec_data.get("icon", "🤖")
    tool_used = exec_data.get("tool_used", "Autonomous Engine")
    action = exec_data.get("action", "")
    bullets = exec_data.get("bullets", [])
    thinking = exec_data.get("thinking", "")
    search_queries = exec_data.get("search_queries", [])
    raw_data_preview = exec_data.get("raw_data_preview", "")
    
    # 1. Action line
    action_html = f'<div class="agent-search-action">🔍 <b>Action:</b> {action}</div>' if action else ""

    # 2. Search queries tags
    queries_html = ""
    if search_queries:
        tags = "".join([f'<span class="query-tag">⚡ {q}</span>' for q in search_queries])
        queries_html = f'<div class="agent-queries-wrap">{tags}</div>'

    # 3. Raw tool data fetched preview
    raw_data_html = ""
    if raw_data_preview:
        raw_data_html = f'''
<div class="fetched-data-box">
<div class="fetched-data-label">📡 Live MCP Data Fetched & Analyzed</div>
<pre class="fetched-data-content">{raw_data_preview}</pre>
</div>
'''

    # 4. Strategic Bullets
    bullets_html = "".join([f'<li class="bullet-item">{b}</li>' for b in bullets])
    
    # 5. Full Step-by-Step Thinking
    thinking_html = f'''
<div class="thinking-callout">
<div class="thinking-label">🧠 Full Agent Reasoning & Strategy</div>
<div class="thinking-body">{thinking}</div>
</div>
''' if thinking else ""

    raw = f'''
<div class="agent-exec-card">
<div class="agent-exec-header">
<div class="agent-exec-title">{icon} {agent_name}</div>
<div class="exec-badges-wrap">
<span class="tool-badge">🛠️ {tool_used}</span>
<span class="status-badge-done">✓ Completed</span>
</div>
</div>
{action_html}
{queries_html}
{raw_data_html}
<ul class="bullet-list">
{bullets_html}
</ul>
{thinking_html}
</div>
'''
    return clean_html(raw)


def render_running_placeholder_html(agent_name: str, action_desc: str) -> str:
    raw = f'''
<div class="running-agent-box">
<div class="running-agent-top">
<div class="radar-spinner"></div>
<div>
<div style="font-size:0.92rem; font-weight:800; color:#f6c050;">⚡ {agent_name} is running...</div>
<div style="font-size:0.75rem; color:#94a3b8; text-transform:uppercase; letter-spacing:0.06em;">Status: Live Tool Execution & LLM Reasoning</div>
</div>
</div>
<div class="running-agent-details">
<div style="font-weight:700; color:#f6c050; font-size:0.75rem; margin-bottom:0.2rem;">📡 ACTIVE FETCH & INVESTIGATION:</div>
<div>{action_desc}</div>
</div>
</div>
'''
    return clean_html(raw)


def render_vertical_timeline_html(
    current_step: str,
    completed_steps: list,
    steps: list,
    executions: dict,
    live_action_desc: str = ""
) -> str:
    """Renders the execution flow as an animated vertical timeline."""
    html_parts = ['<div class="v-timeline">']
    total_steps = len(steps)
    
    for idx, (step_id, step_label, step_desc) in enumerate(steps):
        is_completed = step_id in completed_steps
        is_active = (step_id == current_step) and not is_completed
        is_last = (idx == total_steps - 1)
        
        if is_completed:
            node_class = "completed"
            line_class = "completed"
            node_icon = "✓"
            badge_html = '<span class="v-badge-done">✓ Completed</span>'
        elif is_active:
            node_class = "active"
            line_class = "active"
            node_icon = "⚡"
            badge_html = '<span class="v-badge-active">⚡ Active</span>'
        else:
            node_class = "pending"
            line_class = "pending"
            node_icon = str(idx + 1)
            badge_html = '<span class="v-badge-pending">Queued</span>'
            
        line_html = f'<div class="v-line {line_class}"></div>' if not is_last else ''
        
        title_class = "v-step-title" if (is_completed or is_active) else "v-step-title pending"
        header_html = f'<div class="v-step-header"><span class="{title_class}">{step_label}</span>{badge_html}</div>'
        
        body_html = ""
        if is_completed:
            exec_data = executions.get(step_id, {})
            if exec_data:
                body_html = render_agent_card_html(exec_data)
        elif is_active:
            action_desc = live_action_desc or f"Querying tools & analyzing intelligence for {step_label}..."
            body_html = render_running_placeholder_html(step_label, action_desc)
        else:
            body_html = f'<div class="v-pending-hint">Waiting for prior agents to finish... ({step_desc})</div>'
            
        step_html = f'''
<div class="v-step">
<div class="v-spine">
<div class="v-node {node_class}">{node_icon}</div>
{line_html}
</div>
<div class="v-content">
{header_html}
{body_html}
</div>
</div>
'''
        html_parts.append(step_html)
        
    html_parts.append('</div>')
    return clean_html("".join(html_parts))


# ══════════════════════════════════════════════════════════════════════════
#  3D COLORFUL ROUTE GLOBE  (orthographic → drag to rotate)
# ══════════════════════════════════════════════════════════════════════════
import plotly.graph_objects as go
from geo import geocode, _great_circle, haversine_km, suggest_transport


def build_route_globe(origin: str, destination: str):
    """Colorful orthographic (3D) globe with a glowing great-circle route."""
    o = geocode(origin) if origin else None
    d = geocode(destination) if destination else None

    fig = go.Figure()
    fig.update_geos(
        projection_type="orthographic",
        showland=True, landcolor="#1a6b55",
        showocean=True, oceancolor="#0e2748",
        showcountries=True, countrycolor="#36a888",
        showcoastlines=True, coastlinecolor="#3fcf9b",
        showlakes=True, lakecolor="#0e2748",
        showrivers=True, rivercolor="#2b6fb0",
        bgcolor="rgba(0,0,0,0)",
        lataxis=dict(showgrid=True, gridcolor="rgba(246,192,80,0.14)"),
        lonaxis=dict(showgrid=True, gridcolor="rgba(246,192,80,0.14)"),
    )

    pts = []
    if o and d:
        fig.update_geos(projection_rotation=dict(
            lat=(o[0] + d[0]) / 2, lon=(o[1] + d[1]) / 2, roll=0))
        lats, lons = _great_circle(o[0], o[1], d[0], d[1])
        fig.add_trace(go.Scattergeo(lat=lats, lon=lons, mode="lines",
                                    line=dict(width=8, color="rgba(246,192,80,.28)"), hoverinfo="skip"))
        fig.add_trace(go.Scattergeo(lat=lats, lon=lons, mode="lines",
                                    line=dict(width=3, color="#f6c050"), hoverinfo="skip"))
        pts = [(origin, o, "#1cd4a5", "● From"), (destination, d, "#ff6b4a", "★ To")]
    elif d:
        fig.update_geos(projection_rotation=dict(lat=d[0], lon=d[1], roll=0))
        pts = [(destination, d, "#ff6b4a", "★ To")]
    elif o:
        fig.update_geos(projection_rotation=dict(lat=o[0], lon=o[1], roll=0))
        pts = [(origin, o, "#1cd4a5", "● From")]

    for label, (lat, lon), color, tag in pts:
        fig.add_trace(go.Scattergeo(
            lat=[lat], lon=[lon], mode="markers+text",
            text=[f"  {label.split(',')[0].title()}"], textposition="top center",
            textfont=dict(size=13, color="#f8fafc"),
            marker=dict(size=13, color=color, line=dict(width=2, color="white"), opacity=0.95),
            hovertext=f"{tag}: {label.title()}", hoverinfo="text"))

    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=0, r=0, t=0, b=0), height=470, showlegend=False,
                      font=dict(color="#cbd5e1"), dragmode="orbit")
    return fig, (o is not None, d is not None)


# ── Real satellite Earth (Esri World Imagery tiles — no token needed) ───────
_SAT_TILE = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
_USE_NEW_MAP = hasattr(go, "Scattermap")          # plotly >= 6.1 (MapLibre)
_MapTrace = go.Scattermap if _USE_NEW_MAP else go.Scattermapbox


def _center_zoom(o, d):
    if o and d:
        span = max(abs(o[0] - d[0]), abs(o[1] - d[1]), 1)
        zoom = (1 if span > 120 else 1.5 if span > 80 else 2 if span > 45
                else 3 if span > 20 else 4 if span > 8 else 5)
        return (o[0] + d[0]) / 2, (o[1] + d[1]) / 2, zoom
    if o or d:
        p = o or d
        return p[0], p[1], 3.2
    return 20, 0, 0.6


def build_route_satellite(origin: str, destination: str):
    """Real satellite-imagery map with a glowing great-circle route."""
    o = geocode(origin) if origin else None
    d = geocode(destination) if destination else None

    fig = go.Figure()
    if o and d:
        lats, lons = _great_circle(o[0], o[1], d[0], d[1])
        fig.add_trace(_MapTrace(lat=lats, lon=lons, mode="lines",
                                line=dict(width=4, color="#ffd54a"), hoverinfo="skip"))
    pts = []
    if o:
        pts.append((origin, o, "#19f0c3", "● From"))
    if d:
        pts.append((destination, d, "#ff6b4a", "★ To"))
    for label, (lat, lon), color, tag in pts:
        fig.add_trace(_MapTrace(
            lat=[lat], lon=[lon], mode="markers+text",
            text=[f"  {label.split(',')[0].title()}"], textposition="top right",
            textfont=dict(size=14, color="#ffffff"),
            marker=dict(size=14, color=color),
            hovertext=f"{tag}: {label.title()}", hoverinfo="text"))

    clat, clon, zoom = _center_zoom(o, d)
    layers = [{"below": "traces", "sourcetype": "raster",
               "source": [_SAT_TILE], "sourceattribution": "Esri World Imagery"}]
    if _USE_NEW_MAP:
        fig.update_layout(map_style="white-bg", map_center={"lat": clat, "lon": clon},
                          map_zoom=zoom, map_layers=layers)
    else:
        fig.update_layout(mapbox_style="white-bg", mapbox_center={"lat": clat, "lon": clon},
                          mapbox_zoom=zoom, mapbox_layers=layers)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=470, showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)")
    return fig, (o is not None, d is not None)


def build_route_map_html(origin: str, destination: str, satellite: bool = True, height: int = 470):
    """Animated route map: a ✈️ flies from origin to destination (auto-plays).
    Returns (html, (origin_ok, destination_ok)). Falls back to a static figure
    when only one endpoint (or none) resolves."""
    o = geocode(origin) if origin else None
    d = geocode(destination) if destination else None

    # Not a full route → reuse the static builders (no animation needed).
    if not (o and d):
        fig, ok = (build_route_satellite(origin, destination) if satellite
                   else build_route_globe(origin, destination))
        html = fig.to_html(full_html=False, include_plotlyjs="cdn",
                           config={"responsive": True, "displayModeBar": False,
                                   "scrollZoom": satellite})
        return html, ok

    lats, lons = _great_circle(o[0], o[1], d[0], d[1], n=60)
    _mid = len(lats) // 2
    _km = haversine_km(o, d)
    _dlabel = f"{int(round(_km)):,} km"
    fig = go.Figure()

    if satellite:
        MT = _MapTrace
        fig.add_trace(MT(lat=lats, lon=lons, mode="lines",
                         line=dict(width=4, color="#ffd54a"), hoverinfo="skip"))
        fig.add_trace(MT(lat=[o[0], d[0]], lon=[o[1], d[1]], mode="markers+text",
                         text=[origin.split(",")[0].title(), destination.split(",")[0].title()],
                         textposition="top right", textfont=dict(size=13, color="#ffffff"),
                         marker=dict(size=13, color=["#19f0c3", "#ff6b4a"]), hoverinfo="skip"))
        fig.add_trace(MT(lat=[lats[0]], lon=[lons[0]], mode="markers+text", text=["✈️"],
                         textfont=dict(size=26), textposition="middle center",
                         marker=dict(size=1, color="rgba(0,0,0,0)"), hoverinfo="skip"))
        fig.frames = [go.Frame(data=[MT(lat=[lats[i]], lon=[lons[i]], mode="markers+text",
                      text=["✈️"], textfont=dict(size=26), textposition="middle center",
                      marker=dict(size=1, color="rgba(0,0,0,0)"), hoverinfo="skip")],
                      traces=[2], name=str(i)) for i in range(len(lats))]
        # distance label at the route midpoint
        fig.add_trace(MT(lat=[lats[_mid]], lon=[lons[_mid]], mode="text", text=[f"  {_dlabel}  "],
                         textposition="bottom center", textfont=dict(size=13, color="#ffe9a8"),
                         hoverinfo="skip"))
        clat, clon, zoom = _center_zoom(o, d)
        layers = [{"below": "traces", "sourcetype": "raster",
                   "source": [_SAT_TILE], "sourceattribution": "Esri World Imagery"}]
        if _USE_NEW_MAP:
            fig.update_layout(map_style="white-bg", map_center={"lat": clat, "lon": clon},
                              map_zoom=zoom, map_layers=layers)
        else:
            fig.update_layout(mapbox_style="white-bg", mapbox_center={"lat": clat, "lon": clon},
                              mapbox_zoom=zoom, mapbox_layers=layers)
    else:
        fig.add_trace(go.Scattergeo(lat=lats, lon=lons, mode="lines",
                                    line=dict(width=3, color="#f6c050"), hoverinfo="skip"))
        fig.add_trace(go.Scattergeo(lat=[o[0], d[0]], lon=[o[1], d[1]], mode="markers+text",
                      text=[origin.split(",")[0].title(), destination.split(",")[0].title()],
                      textposition="top center", textfont=dict(size=12, color="#f8fafc"),
                      marker=dict(size=10, color=["#1cd4a5", "#ff6b4a"])))
        fig.add_trace(go.Scattergeo(lat=[lats[0]], lon=[lons[0]], mode="markers+text", text=["✈️"],
                      textfont=dict(size=24), textposition="middle center",
                      marker=dict(size=1, color="rgba(0,0,0,0)")))
        fig.frames = [go.Frame(data=[go.Scattergeo(lat=[lats[i]], lon=[lons[i]], mode="markers+text",
                      text=["✈️"], textfont=dict(size=24), textposition="middle center",
                      marker=dict(size=1, color="rgba(0,0,0,0)"))], traces=[2], name=str(i))
                      for i in range(len(lats))]
        fig.add_trace(go.Scattergeo(lat=[lats[_mid]], lon=[lons[_mid]], mode="text",
                      text=[f"  {_dlabel}  "], textposition="bottom center",
                      textfont=dict(size=13, color="#ffe9a8")))
        fig.update_geos(projection_type="orthographic", showland=True, landcolor="#1a6b55",
                        showocean=True, oceancolor="#0e2748", showcountries=True,
                        countrycolor="#36a888", showcoastlines=True, coastlinecolor="#3fcf9b",
                        showlakes=True, lakecolor="#0e2748",
                        projection_rotation=dict(lat=(o[0] + d[0]) / 2, lon=(o[1] + d[1]) / 2, roll=0),
                        bgcolor="rgba(0,0,0,0)")

    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=height, showlegend=False,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color="#cbd5e1"))
    html = fig.to_html(full_html=False, include_plotlyjs="cdn", auto_play=True,
                       animation_opts={"frame": {"duration": 55, "redraw": True},
                                       "transition": {"duration": 0}, "mode": "immediate"},
                       config={"responsive": True, "displayModeBar": False,
                               "scrollZoom": satellite})
    return html, (True, True)


# ══════════════════════════════════════════════════════════════════════════
#  AUTO-SCROLL  (follows the live agents, then releases for manual scroll)
# ══════════════════════════════════════════════════════════════════════════
def _start_autoscroll():
    components.html("""
    <script>
    (function(){
      try{
        const d = window.parent.document;
        if (window.parent.__wScroll) clearInterval(window.parent.__wScroll);
        let n = 0;
        window.parent.__wScroll = setInterval(function(){
          const c = d.querySelector('section[data-testid="stMain"]')
                 || d.querySelector('section.main')
                 || d.querySelector('[data-testid="stAppViewContainer"]')
                 || d.scrollingElement || d.documentElement || d.body;
          if (c) {
            // Claude-style: only auto-follow while the reader is near the bottom.
            // If they scroll up to read, we stop pulling them back down.
            const gap = c.scrollHeight - c.scrollTop - c.clientHeight;
            if (gap < 260) c.scrollTo({ top: c.scrollHeight, behavior: 'smooth' });
          }
          if (++n > 400) clearInterval(window.parent.__wScroll);   // ~140s safety stop
        }, 350);
      }catch(e){}
    })();
    </script>
    """, height=0)


def _stop_autoscroll():
    components.html("""
    <script>
    try{
      if (window.parent.__wScroll){ clearInterval(window.parent.__wScroll); window.parent.__wScroll = null; }
    }catch(e){}
    </script>
    """, height=0)


# ══════════════════════════════════════════════════════════════════════════
#  PDF EXPORT  (pure-pip: markdown + xhtml2pdf — no system binaries needed)
# ══════════════════════════════════════════════════════════════════════════
def dossier_to_pdf(md_text: str, title: str = "Travel Dossier"):
    """Render the markdown dossier to PDF bytes. Returns None if libs are missing."""
    try:
        import io, re
        import markdown as _md
        from xhtml2pdf import pisa
    except Exception:
        return None

    # Helvetica (xhtml2pdf default) lacks ₹ and emoji glyphs — swap/strip them.
    clean = (md_text or "").replace("₹", "Rs. ")
    clean = re.sub(r"[\U0001F000-\U0001FAFF☀-➿←-⇿⬀-⯿️]", "", clean)

    body = _md.markdown(clean, extensions=["tables", "fenced_code", "nl2br", "sane_lists"])
    html = f"""<html><head><meta charset="utf-8"><style>
      @page {{ size: A4; margin: 1.6cm; }}
      body {{ font-family: Helvetica, Arial, sans-serif; font-size: 10.5px; color: #1f2937; line-height: 1.5; }}
      h1 {{ color: #0ea5e9; font-size: 20px; margin: 0 0 4px; }}
      h2 {{ color: #0b7285; font-size: 15px; border-bottom: 1px solid #cbd5e1; padding-bottom: 3px; margin-top: 16px; }}
      h3 {{ color: #334155; font-size: 12.5px; margin-top: 12px; }}
      table {{ width: 100%; border: 1px solid #94a3b8; margin: 8px 0; }}
      th {{ background: #e0f2fe; border: 1px solid #94a3b8; padding: 5px; text-align: left; font-size: 10px; }}
      td {{ border: 1px solid #cbd5e1; padding: 5px; font-size: 10px; }}
      ul, ol {{ margin: 4px 0 4px 14px; }}
      code {{ background: #f1f5f9; padding: 1px 3px; }}
      .brand {{ color: #64748b; font-size: 9px; margin-top: 2px; }}
    </style></head><body>
      <h1>{title}</h1>
      <div class="brand">Generated by Wanderly &middot; AI Travel Concierge</div>
      <hr/>
      {body}
    </body></html>"""
    buf = io.BytesIO()
    try:
        result = pisa.CreatePDF(html, dest=buf, encoding="utf-8")
    except Exception:
        return None
    return None if result.err else buf.getvalue()


# ══════════════════════════════════════════════════════════════════════════
#  SESSION STATE INITIALIZATION
# ══════════════════════════════════════════════════════════════════════════
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "thread_id" not in st.session_state:
    st.session_state.thread_id = "wanderer_user_01"

if "current_dossier" not in st.session_state:
    st.session_state.current_dossier = ""

if "intermediate_findings" not in st.session_state:
    st.session_state.intermediate_findings = {}

if "latest_thoughts" not in st.session_state:
    st.session_state.latest_thoughts = {}

if "agent_executions" not in st.session_state:
    st.session_state.agent_executions = {}

if "queued_prompt" not in st.session_state:
    st.session_state.queued_prompt = None

if "hitl_stage" not in st.session_state:
    st.session_state.hitl_stage = "idle"  # idle | awaiting_approval | finalized


# ══════════════════════════════════════════════════════════════════════════
#  SIDEBAR: CONTROLS & ARCHITECTURE
# ══════════════════════════════════════════════════════════════════════════
# Shared travel/nature imagery for both the top ribbon and the permanent sidebar strip
_RIBBON = [
    ("Tokyo",      "https://images.unsplash.com/photo-1540959733332-eab4deabeeaf?w=500&q=70"),
    ("Paris",      "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=500&q=70"),
    ("Swiss Alps", "https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?w=500&q=70"),
    ("Bangkok",    "https://images.unsplash.com/photo-1508009603885-50cf7c579365?w=500&q=70"),
    ("Dubai",      "https://images.unsplash.com/photo-1512453979798-5ea266f8880c?w=500&q=70"),
]


def _ribbon_html(mini: bool = False) -> str:
    tiles = "".join(
        f'<div class="tcard" data-label="{lbl}" style="background-image:url(\'{u}\')"></div>'
        for lbl, u in (_RIBBON * 2))
    cls = "tmarquee mini" if mini else "tmarquee"
    return f'<div class="{cls}"><div class="tmarquee-track">{tiles}</div></div>'


with st.sidebar:
    st.markdown("<h2 style='font-family:Playfair Display, serif; margin:0;'>🧭 Wanderly</h2>", unsafe_allow_html=True)
    st.caption("Autonomous Travel Intelligence with MCP & LangGraph")
    st.markdown("---")

    # Session ID
    st.session_state.thread_id = st.text_input(
        "Traveler Session ID",
        value=st.session_state.thread_id,
        help="Keeps your continuous trip memory checkpointed in PostgreSQL"
    )

    # Human-in-the-Loop Toggle
    st.markdown("<div style='font-size:0.75rem; font-weight:700; color:#ff6b4a; text-transform:uppercase; letter-spacing:0.1em; margin-top:1rem;'>Workflow Mode</div>", unsafe_allow_html=True)
    hitl_enabled = st.toggle("Human-in-the-Loop (HITL)", value=False, help="Review intermediate flight/hotel/weather data and adjust preferences before the final itinerary is synthesized.")

    st.markdown("---")

    # Travel Preferences / Feedback Selectors
    st.markdown("<div style='font-size:0.75rem; font-weight:700; color:#1cd4a5; text-transform:uppercase; letter-spacing:0.1em; margin-bottom:0.6rem;'>Trip Preferences</div>", unsafe_allow_html=True)
    
    pref_pace = st.selectbox(
        "Travel Pace",
        ["⚖️ Balanced (Sights + Relaxation)", "⚡ Fast-Paced (See Everything)", "🌿 Leisure (Slow & Relaxed)"],
        index=0
    )

    pref_stay = st.selectbox(
        "Accommodation Style",
        ["🏨 Boutique & Authentic", "✨ 5-Star Luxury", "🎒 Value & Central Budget"],
        index=0
    )

    pref_flight = st.selectbox(
        "Flight Strategy",
        ["🏷️ Best Value (Layovers OK)", "⚡ Direct Flights Only", "🌟 Premium Economy / Business"],
        index=0
    )

    st.markdown("---")

    # Clear Chat Memory Button
    if st.button("🗑️ Reset Trip Memory", use_container_width=True):
        st.session_state.chat_history = []
        st.session_state.current_dossier = ""
        st.session_state.intermediate_findings = {}
        st.session_state.latest_thoughts = {}
        st.session_state.agent_executions = {}
        st.session_state.hitl_stage = "idle"
        st.success("Session memory cleared!")
        st.rerun()

    st.markdown("<div style='font-size:0.75rem; font-weight:700; color:#94a3b8; text-transform:uppercase; letter-spacing:0.1em; margin-top:1.5rem;'>System Guardrails</div>", unsafe_allow_html=True)
    st.caption("🛡️ Active: Prompt Injection Defense, Travel Scope Validation, PII Scrubbing, Schema Guard.")

    # Permanent little moving travel strip (always on screen)
    st.markdown("<div style='font-size:0.7rem; font-weight:700; color:#f6c050; text-transform:uppercase; letter-spacing:0.1em; margin-top:1.3rem;'>✨ Wanderlust</div>", unsafe_allow_html=True)
    st.markdown(_ribbon_html(mini=True), unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════
#  HERO SECTION
# ══════════════════════════════════════════════════════════════════════════
st.markdown("""
<div class="hero-box">
    <div class="hero-badge">⚡ LangGraph Multi-Agent Architecture</div>
    <div class="hero-h1">AI Trip Studio & Concierge</div>
    <div class="hero-p">Live flight intelligence, curated hotel shortlists, real-time climate forecasting, and executive-grade travel itineraries with continuous conversation.</div>
</div>
""", unsafe_allow_html=True)

# ── Continuously-moving travel / nature inspiration ribbon ──
st.markdown(_ribbon_html(mini=False), unsafe_allow_html=True)

# ── Destination Quick Inspiration Strip ──
DESTINATIONS = [
    ("🇯🇵 Tokyo",   "https://images.unsplash.com/photo-1540959733332-eab4deabeeaf?w=400&q=70"),
    ("🇫🇷 Paris",   "https://images.unsplash.com/photo-1502602898657-3e91760cbb34?w=400&q=70"),
    ("🇨🇭 Swiss Alps", "https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?w=400&q=70"),
    ("🇹🇭 Bangkok", "https://images.unsplash.com/photo-1508009603885-50cf7c579365?w=400&q=70"),
    ("🇦🇪 Dubai",   "https://images.unsplash.com/photo-1512453979798-5ea266f8880c?w=400&q=70"),
]
dcols = st.columns(5)
for col, (name, img_url) in zip(dcols, DESTINATIONS):
    with col:
        st.markdown(f"""
        <div class="dest-card">
            <img src="{img_url}" alt="{name}"/>
            <div class="tag">{name}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════
#  ROUTE EXPLORER: 3D COLORFUL GLOBE (from → to)
# ══════════════════════════════════════════════════════════════════════════
st.markdown("<div class='panel-title'>🌍 Route Explorer · Watch a ✈️ fly your route</div>", unsafe_allow_html=True)
rc1, rc2 = st.columns(2)
with rc1:
    route_from = st.text_input("From", key="route_from", placeholder="e.g. Mumbai")
with rc2:
    route_to = st.text_input("To", key="route_to", placeholder="e.g. Tokyo")

_map_view = st.radio("Map view", ["🛰️ Satellite", "🌐 3D Globe"], horizontal=True,
                     index=0, label_visibility="collapsed")

if route_from or route_to:
    _is_sat = _map_view.startswith("🛰️")
    _move_hint = "drag to pan · scroll to zoom in" if _is_sat else "drag to rotate the globe"
    try:
        _map_html, (_o_ok, _d_ok) = build_route_map_html(route_from, route_to, satellite=_is_sat, height=460)
        st.markdown("<div class='globe-wrap'>", unsafe_allow_html=True)
        components.html(_map_html, height=472, scrolling=False)
        st.markdown("</div>", unsafe_allow_html=True)
    except Exception:
        # Safety fallback to a static chart if the animated embed fails
        _mfig, (_o_ok, _d_ok) = (build_route_satellite(route_from, route_to) if _is_sat
                                 else build_route_globe(route_from, route_to))
        st.markdown("<div class='globe-wrap'>", unsafe_allow_html=True)
        st.plotly_chart(_mfig, use_container_width=True,
                        config={"displayModeBar": False, "scrollZoom": _is_sat})
        st.markdown("</div>", unsafe_allow_html=True)
    _notes = []
    if route_from and not _o_ok:
        _notes.append(f"couldn't place **{route_from}**")
    if route_to and not _d_ok:
        _notes.append(f"couldn't place **{route_to}**")
    if _notes:
        st.caption("🔎 " + ", ".join(_notes) + " — the planner still works; try a nearby major city for the map.")
    elif _o_ok and _d_ok:
        _oc, _dc = geocode(route_from), geocode(route_to)
        if _oc and _dc:
            _km = haversine_km(_oc, _dc)
            _mode_lbl, st.session_state["_transport_hint"] = suggest_transport(_km)
            st.caption(f"🧭 {route_from.title()} → {route_to.title()} · {_mode_lbl} · {_move_hint}")
        else:
            st.caption(f"🧭 {route_from.title()} → {route_to.title()} · {_move_hint}")
    elif route_to:
        st.caption(f"📍 Destination set to {route_to.title()} · used for planning when your chat has no city")
else:
    st.caption("Type a departure city and destination above to plot your route — and it feeds the planner too.")

st.markdown("<br>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════
#  FUNCTION: RUN AGENT PIPELINE
# ══════════════════════════════════════════════════════════════════════════
def run_agent_workflow(prompt: str, is_followup: bool = False):
    _start_autoscroll()   # follow the live agent crew as cards stream in
    config = {"configurable": {"thread_id": st.session_state.thread_id}}

    state_input = {
        "messages": [HumanMessage(content=prompt)],
        "user_query": prompt,
        "destination": "",
        "preferences": {
            "pace": pref_pace,
            "stay_style": pref_stay,
            "flight_pref": pref_flight
        },
        "flight_results": st.session_state.intermediate_findings.get("flight_results", ""),
        "hotel_results": st.session_state.intermediate_findings.get("hotel_results", ""),
        "weather_results": st.session_state.intermediate_findings.get("weather_results", ""),
        "agent_thoughts": st.session_state.latest_thoughts,
        "agent_executions": st.session_state.agent_executions,
        "itinerary": "",
        "final_dossier": st.session_state.current_dossier,
        "llm_calls": 0,
        "is_followup": is_followup,
        "guardrail_status": {}
    }

    pipeline_steps = [
        ("guardrail", "🛡️ Security & Scope Guardrail", "Input safety & destination bounds"),
        ("flight_agent", "✈️ Aviation & Route Intelligence", "AviationStack MCP route & fare mapping"),
        ("hotel_agent", "🏨 Hotel & Stay Concierge", "Tavily MCP live accommodations crawl"),
        ("weather_agent", "🌤️ Climate & Smart Packing", "OpenWeather MCP forecast & packing essentials"),
        ("dossier_agent", "📋 Master Dossier Architect", "Executive itinerary synthesis & budget breakdown")
    ] if not is_followup else [
        ("guardrail", "🛡️ Security & Scope Guardrail", "Input safety & destination bounds"),
        ("followup_agent", "💬 Continuous Consultant", "Contextual itinerary adaptation in PostgreSQL")
    ]

    completed_steps = []

    # Visual vertical progress timeline container
    with st.status("⚡ Orchestrating Autonomous Travel Crew (Vertical Workflow)...", expanded=True) as status_box:
        timeline_ph = st.empty()

        timeline_ph.markdown(
            render_vertical_timeline_html(
                "guardrail",
                completed_steps,
                pipeline_steps,
                st.session_state.agent_executions,
                "Scanning prompt for injections & verifying travel scope..."
            ),
            unsafe_allow_html=True
        )

        for chunk in app.stream(state_input, config=config, stream_mode="updates"):
            for node_name, update in chunk.items():
                # Capture thoughts and structured executions
                if "agent_thoughts" in update:
                    st.session_state.latest_thoughts.update(update["agent_thoughts"])
                if "agent_executions" in update:
                    st.session_state.agent_executions.update(update["agent_executions"])

                if node_name == "guardrail":
                    g_status = update.get("guardrail_status", {})
                    if not g_status.get("is_safe", True) or not g_status.get("is_travel_related", True):
                        status_box.update(label="🛡️ Guardrail Intervention", state="error", expanded=True)
                        reason_msg = g_status.get("reason", "Out of bounds query.")
                        suggested = g_status.get("suggested_options", [])
                        if suggested:
                            reason_msg += "\n\n**Try exploring instead:**\n" + "\n".join([f"- *{s}*" for s in suggested])
                        st.warning(reason_msg)
                        return reason_msg

                    completed_steps.append("guardrail")
                    next_node = "followup_agent" if is_followup else "flight_agent"
                    next_desc = (
                        "Retrieving trip context from PostgreSQL memory & analyzing feedback..."
                        if is_followup
                        else "Connecting to AviationStack MCP (list_airports, list_airlines) → Fetching active airport hubs & route corridors..."
                    )
                    timeline_ph.markdown(
                        render_vertical_timeline_html(
                            next_node,
                            completed_steps,
                            pipeline_steps,
                            st.session_state.agent_executions,
                            next_desc
                        ),
                        unsafe_allow_html=True
                    )

                elif node_name == "flight_agent":
                    if "flight_results" in update:
                        st.session_state.intermediate_findings["flight_results"] = update["flight_results"]
                    completed_steps.append("flight_agent")
                    timeline_ph.markdown(
                        render_vertical_timeline_html(
                            "hotel_agent",
                            completed_steps,
                            pipeline_steps,
                            st.session_state.agent_executions,
                            "Calling Tavily MCP live search → Crawling boutique & authentic stays, neighborhood safety ratings, and current nightly tariffs..."
                        ),
                        unsafe_allow_html=True
                    )

                elif node_name == "hotel_agent":
                    if "hotel_results" in update:
                        st.session_state.intermediate_findings["hotel_results"] = update["hotel_results"]
                    completed_steps.append("hotel_agent")
                    timeline_ph.markdown(
                        render_vertical_timeline_html(
                            "weather_agent",
                            completed_steps,
                            pipeline_steps,
                            st.session_state.agent_executions,
                            "Invoking OpenWeather MCP (get_current_weather, get_forecast) → Fetching live temperature, precipitation risks, and 5-day outlook..."
                        ),
                        unsafe_allow_html=True
                    )

                elif node_name == "weather_agent":
                    if "weather_results" in update:
                        st.session_state.intermediate_findings["weather_results"] = update["weather_results"]
                    completed_steps.append("weather_agent")
                    timeline_ph.markdown(
                        render_vertical_timeline_html(
                            "dossier_agent",
                            completed_steps,
                            pipeline_steps,
                            st.session_state.agent_executions,
                            "Orchestrating Chief Travel Architect → Synthesizing flight schedules, neighborhood stays, weather data, and custom budget pillars into Master Dossier..."
                        ),
                        unsafe_allow_html=True
                    )

                elif node_name == "dossier_agent":
                    if "final_dossier" in update:
                        st.session_state.current_dossier = update["final_dossier"]
                    completed_steps.append("dossier_agent")
                    timeline_ph.markdown(
                        render_vertical_timeline_html(
                            "completed",
                            completed_steps,
                            pipeline_steps,
                            st.session_state.agent_executions
                        ),
                        unsafe_allow_html=True
                    )

                elif node_name == "followup_agent":
                    completed_steps.append("followup_agent")
                    timeline_ph.markdown(
                        render_vertical_timeline_html(
                            "completed",
                            completed_steps,
                            pipeline_steps,
                            st.session_state.agent_executions
                        ),
                        unsafe_allow_html=True
                    )
                    msgs = update.get("messages", [])
                    if msgs:
                        status_box.update(label="✨ Workflow Complete · Plan Context Adapted", state="complete", expanded=False)
                        return msgs[-1].content

        status_box.update(label="✨ Travel Intelligence Complete · Master Dossier Ready", state="complete", expanded=False)

    return st.session_state.current_dossier


# ══════════════════════════════════════════════════════════════════════════
#  HUMAN-IN-THE-MIDDLE (HITL) APPROVAL INTERFACE
# ══════════════════════════════════════════════════════════════════════════
if hitl_enabled and st.session_state.intermediate_findings.get("flight_results") and st.session_state.hitl_stage == "awaiting_approval":
    st.markdown("""
    <div class="panel-card" style="border-left: 4px solid #f6c050;">
        <div class="panel-title" style="color:#f6c050;">⚖️ Human-in-the-Loop: Review Agent Research</div>
        <p style="color:#94a3b8; font-size:0.92rem;">The agent crew has gathered flight intelligence, hotel options, and weather insights. Review the raw findings and confirm or tweak preferences before synthesizing the final itinerary.</p>
    </div>
    """, unsafe_allow_html=True)

    r_tab1, r_tab2, r_tab3 = st.tabs(["✈️ Flights Found", "🏨 Accommodations", "🌤️ Climate & Packing"])
    with r_tab1:
        st.markdown(st.session_state.intermediate_findings.get("flight_results", "N/A"))
    with r_tab2:
        st.markdown(st.session_state.intermediate_findings.get("hotel_results", "N/A"))
    with r_tab3:
        st.markdown(st.session_state.intermediate_findings.get("weather_results", "N/A"))

    hitl_col1, hitl_col2 = st.columns([2, 1])
    with hitl_col1:
        custom_tweak = st.text_input("Any specific tweaks before finalizing? (e.g., 'Ensure hotels are near metro' or 'Budget under ₹1.5L')", key="hitl_tweak")
    with hitl_col2:
        st.write("")
        st.write("")
        if st.button("🚀 Approve & Generate Final Dossier", type="primary", use_container_width=True):
            st.session_state.hitl_stage = "finalized"
            approval_prompt = f"Proceed with final dossier. Additional traveler requirement: {custom_tweak}" if custom_tweak else "Proceed with final dossier."
            with st.chat_message("assistant"):
                result = run_agent_workflow(approval_prompt, is_followup=False)
                st.markdown(DOSSIER_BADGE_HTML, unsafe_allow_html=True)
                st.markdown(result)
                _stop_autoscroll()
            st.session_state.chat_history.append({"role": "assistant", "content": result})
            st.session_state._scroll_to_answer = True
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════
#  PERSISTENT CHAT HISTORY DISPLAY
# ══════════════════════════════════════════════════════════════════════════
st.markdown("<div class='panel-title'>💬 Continuous Trip Consultation</div>", unsafe_allow_html=True)

_last_idx = len(st.session_state.chat_history) - 1
for _i, msg in enumerate(st.session_state.chat_history):
    with st.chat_message(msg["role"]):
        # Anchor at the top of the most recent answer so we can jump here after planning.
        if msg["role"] == "assistant" and _i == _last_idx:
            st.markdown("<div id='wanderly-answer-top'></div>", unsafe_allow_html=True)
        if msg["role"] == "assistant" and ("# 🧭" in msg["content"] or "Master Dossier" in msg["content"] or "Travel Master Dossier" in msg["content"]):
            st.markdown(DOSSIER_BADGE_HTML, unsafe_allow_html=True)
        st.markdown(msg["content"])

# ── Render Crisp Step-by-Step Thinking & Vertical Workflow Timeline ──
if st.session_state.agent_executions:
    with st.expander("⚡ Step-by-Step Agent Execution & Reasoning Timeline", expanded=False):
        steps = [
            ("guardrail", "🛡️ Security & Scope Guardrail", "Input safety & destination bounds"),
            ("flight_agent", "✈️ Aviation & Route Intelligence", "AviationStack MCP route & fare mapping"),
            ("hotel_agent", "🏨 Hotel & Stay Concierge", "Tavily MCP live accommodations crawl"),
            ("weather_agent", "🌤️ Climate & Smart Packing", "OpenWeather MCP forecast & packing essentials"),
            ("dossier_agent", "📋 Master Dossier Architect", "Executive itinerary synthesis & budget breakdown"),
            ("followup_agent", "💬 Continuous Consultant", "Contextual itinerary adaptation in PostgreSQL")
        ]
        active_steps = [s for s in steps if s[0] in st.session_state.agent_executions]
        completed = list(st.session_state.agent_executions.keys())
        st.markdown(render_vertical_timeline_html("completed", completed, active_steps, st.session_state.agent_executions), unsafe_allow_html=True)
elif st.session_state.latest_thoughts:
    with st.expander("🧠 Crisp Agent Thinking & Decision Log", expanded=False):
        for agent_key, thought_text in st.session_state.latest_thoughts.items():
            icon_map = {
                "guardrail": "🛡️ Guardrail",
                "flight": "✈️ Flight Intelligence",
                "hotel": "🏨 Stay Curation",
                "weather": "🌤️ Climate Analysis",
                "dossier": "📋 Master Synthesis",
                "followup": "💬 Feedback Adaptation"
            }
            title = icon_map.get(agent_key, agent_key.title())
            st.markdown(clean_html(f"""
            <div class="thinking-box">
                <div class="thinking-title">{title}</div>
                <div>{thought_text}</div>
            </div>
            """), unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════
#  CURRENT DOSSIER / EXPORT SECTION
# ══════════════════════════════════════════════════════════════════════════
if st.session_state.current_dossier and len(st.session_state.current_dossier) > 150:
    st.markdown("---")
    st.markdown("<div class='panel-title'>📋 Executive Travel Dossier</div>", unsafe_allow_html=True)
    
    # Save to disk (markdown copy) + build PDF
    save_dir = os.path.join(os.path.dirname(__file__), "travel_plans")
    os.makedirs(save_dir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d")
    base = f"dossier_{st.session_state.thread_id}_{stamp}"
    md_path = os.path.join(save_dir, base + ".md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(st.session_state.current_dossier)

    _trip_title = f"Travel Dossier · {(st.session_state.get('route_to') or '').title() or 'Your Trip'}"
    pdf_bytes = dossier_to_pdf(st.session_state.current_dossier, title=_trip_title)

    # Also save the PDF to disk when available
    if pdf_bytes:
        try:
            with open(os.path.join(save_dir, base + ".pdf"), "wb") as f:
                f.write(pdf_bytes)
        except Exception:
            pass

    dl_col1, dl_col2, dl_col3 = st.columns([1.4, 1, 2])
    with dl_col1:
        if pdf_bytes:
            st.download_button(
                "⬇️ Download PDF Dossier",
                data=pdf_bytes,
                file_name=base + ".pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        else:
            st.download_button(
                "⬇️ Download Dossier (.md)",
                data=st.session_state.current_dossier,
                file_name=base + ".md",
                mime="text/markdown",
                use_container_width=True,
                help="For PDF export, run:  pip install markdown xhtml2pdf  then rerun the app.",
            )
    with dl_col2:
        st.download_button(
            "⬇️ Markdown",
            data=st.session_state.current_dossier,
            file_name=base + ".md",
            mime="text/markdown",
            use_container_width=True,
        )
    with dl_col3:
        _saved = f"{base}.pdf" if pdf_bytes else f"{base}.md"
        st.markdown(f"<div style='color:#1cd4a5; padding-top:0.5rem;'>💾 Auto-saved to <code>travel_plans/{_saved}</code></div>", unsafe_allow_html=True)

    if not pdf_bytes:
        st.warning("📄 **PDF export is off** because the PDF libraries aren't installed in this environment. "
                   "Turn it on by running this with the **same Python you launch the app with**, then restart:\n\n"
                   "`.\\venv\\Scripts\\python.exe -m pip install markdown xhtml2pdf`")


# ══════════════════════════════════════════════════════════════════════════
#  CHAT INPUT & QUICK FEEDBACK CHIPS
# ══════════════════════════════════════════════════════════════════════════
# Quick starters if chat is empty
if not st.session_state.chat_history:
    st.markdown("<div style='font-size:0.75rem; font-weight:700; color:#94a3b8; text-transform:uppercase; letter-spacing:0.1em; margin-bottom:0.6rem;'>Quick Starter Ideas</div>", unsafe_allow_html=True)
    qcols = st.columns(4)
    quick_queries = [
        "7-day Japan under ₹2 Lakhs",
        "Paris 5-day cultural trip",
        "Dubai luxury weekend getaway",
        "10-day Bali budget backpacking"
    ]
    for qc, qtext in zip(qcols, quick_queries):
        with qc:
            if st.button(qtext, key=f"btn_{qtext}", use_container_width=True):
                st.session_state.queued_prompt = qtext
                st.rerun()

# Continuous Chat Input
user_prompt = st.chat_input("Ask Wanderly: plan a trip, change Day 3, find cheaper stays, or ask about packing...")

# Unified Prompt Execution in Full-Width Main Layout
prompt_to_process = None
if st.session_state.get("queued_prompt"):
    prompt_to_process = st.session_state.queued_prompt
    st.session_state.queued_prompt = None
elif user_prompt:
    prompt_to_process = user_prompt

if prompt_to_process:
    # Is this a follow-up to an existing plan, or a brand-new trip?
    has_prior_plan = bool(st.session_state.current_dossier and len(st.session_state.current_dossier) > 100)

    # 0. Only for a NEW plan: if the typed message names no city but the Route
    #    Explorer From/To boxes are filled, fold them in so the planner gets a
    #    destination. We do NOT do this for follow-ups — otherwise an off-topic
    #    follow-up ("revise the definition of agentic AI") would be silently
    #    turned into a travel request and bypass the guardrail.
    effective_prompt = prompt_to_process
    if not has_prior_plan:
        try:
            if geocode(prompt_to_process) is None:
                _rt = (st.session_state.get("route_to") or "").strip()
                _rf = (st.session_state.get("route_from") or "").strip()
                if _rt:
                    effective_prompt = f"{prompt_to_process} — plan this trip to {_rt}"
                    if _rf:
                        effective_prompt += f" departing from {_rf}"
            # Attach the transport-mode hint so the planner recommends the right mode
            # (e.g. road/rail for short hops instead of an absurd 150 km flight).
            _hint = st.session_state.get("_transport_hint")
            if _hint:
                effective_prompt += f"\n\n[Transport note for the flight section: {_hint}]"
        except Exception:
            effective_prompt = prompt_to_process

    # 1. Display the user's original query in chat
    st.session_state.chat_history.append({"role": "user", "content": prompt_to_process})
    with st.chat_message("user"):
        st.markdown(prompt_to_process)

    # 3. Execute workflow and render in full width
    with st.chat_message("assistant"):
        response = run_agent_workflow(effective_prompt, is_followup=has_prior_plan)
        st.markdown(DOSSIER_BADGE_HTML, unsafe_allow_html=True)
        st.markdown(response)
        _stop_autoscroll()   # final output is in view — release for manual scroll

    st.session_state.chat_history.append({"role": "assistant", "content": response})
    st.session_state._scroll_to_answer = True   # land on the TOP of the new plan
    st.rerun()

# ══════════════════════════════════════════════════════════════════════════
#  POST-RENDER: after a plan is generated, jump to the TOP of the final output
#  (not the bottom), then let the user scroll freely.
# ══════════════════════════════════════════════════════════════════════════
if st.session_state.get("_scroll_to_answer"):
    st.session_state._scroll_to_answer = False
    components.html("""
    <script>
    try{
      if (window.parent.__wScroll){ clearInterval(window.parent.__wScroll); window.parent.__wScroll = null; }
      const d = window.parent.document;
      setTimeout(function(){
        const el = d.getElementById('wanderly-answer-top');
        if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 350);
    }catch(e){}
    </script>
    """, height=0)