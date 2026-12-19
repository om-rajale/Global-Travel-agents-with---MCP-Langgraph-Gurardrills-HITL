# ✈️ Wanderly — Autonomous AI Travel Concierge

A production-grade, multi-agent travel planner. An AI crew (Flight, Hotel,
Weather, Dossier) is orchestrated with **LangGraph**, powered by **Groq**, and
fed live data through **MCP** tools. It ships with a hardened security
guardrail, a live world-map route view, and a lively real-time agent panel.

![stack](https://img.shields.io/badge/LangGraph-orchestration-38bdf8) ![mcp](https://img.shields.io/badge/MCP-tools-34d399) ![guardrails](https://img.shields.io/badge/guardrails-hardened-f472b6)

---

## ✨ What's inside

- **World-map route view** — type *From* and *To* and see the great-circle
  route drawn instantly (offline — no map API key needed).
- **Live agent crew** — each agent shows **QUEUED → RUNNING → DONE** with its
  reasoning bullets. Flight, Hotel and Weather run **in parallel**.
- **Hardened guardrails** — prompt-injection, jailbreak, homoglyph/leetspeak
  evasion, harmful-content and system-prompt-leak defenses, with output
  secret-redaction.
- **Executive dossier** — flights, stays, climate, day-by-day itinerary,
  budget table and safety tips, downloadable as Markdown.
- **Continuous chat** — refine the plan ("make day 3 cheaper") with memory.
- **Graceful degradation** — runs even without PostgreSQL or the AviationStack
  server; components fall back instead of crashing.

---

## 🚀 Quick start

### 1. Extract and enter the folder
```bash
cd wanderly
```

### 2. Create & activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Add your API keys
Copy the template and fill in your keys:

**Windows:** `copy .env.example .env`  **·**  **macOS/Linux:** `cp .env.example .env`

Then open `.env` and set at least `GROQ_API_KEY`, `TAVILY_API_KEY`, and
`OPENWEATHER_API_KEY`. `AVIATIONSTACK_API_KEY` and `DATABASE_URL` are optional.

### 5. Run
```bash
streamlit run frontend.py
```
Open **http://localhost:8501**, enter *From* / *To*, and click **Plan my trip**.

---

## 🧠 Architecture

```
User ──▶ 🛡️ Guardrail ──▶ ┌─ ✈️ Flight ─┐
                          ├─ 🏨 Hotel  ─┤ ──▶ 📋 Dossier ──▶ Memory (Postgres / in-memory)
                          └─ 🌤️ Weather ┘
          follow-up ────▶ 💬 Continuous Consultant
```

The three research agents are independent, so they execute concurrently
(LangGraph fan-out / fan-in with state reducers), roughly halving plan time
versus running them in sequence.

| File | Role |
|---|---|
| `frontend.py` | Streamlit UI: map, live agent panel, dossier, follow-up chat |
| `main.py` | LangGraph graph, agents, parallel orchestration, checkpointer |
| `guardrails.py` | Hardened input/output security & travel-scope validation |
| `mcp_client.py` | Resilient MCP connectivity (Tavily, AviationStack, Weather) |
| `geo.py` | Offline geocoder + Plotly route-map builder |
| `custom_weather_mcp_server.py` | Local OpenWeather MCP server |

---

## 🔌 Optional: AviationStack live flights

The `aviationstack-mcp/` folder is where the optional AviationStack MCP server
lives. If it isn't installed, the Flight agent automatically uses built-in
route intelligence — the app still runs fully. To enable live flight data,
install the `aviationstack_mcp` package into the project environment and set
`AVIATIONSTACK_API_KEY` in `.env`.

---

## 🧪 Tests

```bash
python test_guardrails.py        # adversarial guardrail suite (no keys needed)
python test_parallel_graph.py    # proves parallel fan-out/fan-in (needs langgraph)
```

---

## 🛠️ Troubleshooting

| Issue | Fix |
|---|---|
| `Backend not ready — check your .env` | A required API key is missing/invalid in `.env`. |
| Map says "couldn't place X" | Use a major city name; planning still works. |
| `connection refused` on Postgres | Leave `DATABASE_URL` blank to use in-memory memory. |
| Streamlit ignores edits | Stop (Ctrl+C) and rerun `streamlit run frontend.py`. |
