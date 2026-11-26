import os
import time
from datetime import datetime
import streamlit as st
from langchain_core.messages import HumanMessage, AIMessage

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
#  FUNCTION: RUN AGENT PIPELINE
# ══════════════════════════════════════════════════════════════════════════
def run_agent_workflow(prompt: str, is_followup: bool = False):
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
            st.session_state.chat_history.append({"role": "assistant", "content": result})
            st.rerun()


# ══════════════════════════════════════════════════════════════════════════
#  PERSISTENT CHAT HISTORY DISPLAY
# ══════════════════════════════════════════════════════════════════════════
st.markdown("<div class='panel-title'>💬 Continuous Trip Consultation</div>", unsafe_allow_html=True)

for msg in st.session_state.chat_history:
    with st.chat_message(msg["role"]):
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
    
    # Save to disk
    save_dir = os.path.join(os.path.dirname(__file__), "travel_plans")
    os.makedirs(save_dir, exist_ok=True)
    filename = f"dossier_{st.session_state.thread_id}_{datetime.now().strftime('%Y%m%d')}.md"
    file_path = os.path.join(save_dir, filename)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(st.session_state.current_dossier)

    dl_col1, dl_col2 = st.columns([1, 3])
    with dl_col1:
        st.download_button(
            "⬇️ Download Markdown Dossier",
            data=st.session_state.current_dossier,
            file_name=filename,
            mime="text/markdown",
            use_container_width=True
        )
    with dl_col2:
        st.markdown(f"<div style='color:#1cd4a5; padding-top:0.5rem;'>💾 Auto-saved to <code>travel_plans/{filename}</code></div>", unsafe_allow_html=True)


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
    # 1. Display user query in chat
    st.session_state.chat_history.append({"role": "user", "content": prompt_to_process})
    with st.chat_message("user"):
        st.markdown(prompt_to_process)

    # 2. Check if this is a follow-up or new request
    has_prior_plan = bool(st.session_state.current_dossier and len(st.session_state.current_dossier) > 100)
    
    # 3. Execute workflow and render in full width
    with st.chat_message("assistant"):
        response = run_agent_workflow(prompt_to_process, is_followup=has_prior_plan)
        st.markdown(DOSSIER_BADGE_HTML, unsafe_allow_html=True)
        st.markdown(response)

    st.session_state.chat_history.append({"role": "assistant", "content": response})
    st.rerun()