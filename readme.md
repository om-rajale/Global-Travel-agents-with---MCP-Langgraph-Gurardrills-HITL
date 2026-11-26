# ✈️ Wanderly: Autonomous AI Travel Planning & Concierge Studio

An enterprise-grade, multi-agent AI travel concierge that coordinates flight intelligence, stay curation, real-time climate forecasting, and executive-level itinerary drafting with **continuous conversational memory**, **human-in-the-loop review**, and **active AI security guardrails** — powered by **LangGraph**, **Groq LLM**, **MCP (Model Context Protocol)**, and **PostgreSQL**.

---

## 🧭 Architecture Overview

```
                        ┌───────────────────────────────┐
                        │  User Prompt / Follow-Up Chat │
                        └──────────────┬────────────────┘
                                       ▼
                        ┌───────────────────────────────┐
                        │   🛡️ AI Security Guardrails    │
                        │ (Prompt Injection & Scope)   │
                        └──────────────┬────────────────┘
                                       │
                ┌──────────────────────┴──────────────────────┐
                ▼                                             ▼
        [New Trip Request]                           [Conversational Follow-up]
                │                                             │
                ▼                                             ▼
       ┌─────────────────┐                           ┌─────────────────┐
       │ ✈️ Flight Agent  │                           │ 💬 Follow-Up    │
       │ (Aviation MCP)  │                           │    Agent        │
       └────────┬────────┘                           └────────┬────────┘
                ▼                                             │
       ┌─────────────────┐                                    │
       │ 🏨 Hotel Agent   │                                    │
       │ (Tavily MCP)    │                                    │
       └────────┬────────┘                                    │
                ▼                                             │
       ┌─────────────────┐                                    │
       │ 🌤️ Weather Agent │                                    │
       │ (OpenWeather)   │                                    │
       └────────┬────────┘                                    │
                ▼                                             │
    [Optional HITL Review Gate]                               │
                ▼                                             │
       ┌─────────────────┐                                    │
       │ 📋 Dossier Agent │ ◄─────────────────────────────────┘
       │ (Executive Plan)│
       └────────┬────────┘
                ▼
  PostgreSQL Persistent Memory Checkpointer
```

---

## 🚀 Key Enhancements

- 🛡️ **Active AI Guardrails (`guardrails.py`)**: Sanitizes prompts, defends against prompt injections and jailbreaks, blocks off-topic requests (e.g. coding/hacking), and validates travel boundaries.
- 💬 **Continuous Multi-Turn Chat**: Seamless back-and-forth conversation powered by PostgreSQL checkpointing (`thread_id`). You can say *"Change Day 3"*, *"Find vegetarian restaurants"*, or *"Reduce the budget by 20%"* without re-running previous agent steps.
- ⚙️ **Interactive Preferences & Feedback Options**: Instant selectable controls for Travel Pace, Accommodation Style, and Flight Strategy.
- ⚖️ **Human-in-the-Loop (HITL) Mode**: Optional review gate enabling travelers to inspect raw flight and hotel findings and refine options before synthesizing the final itinerary.
- 🧠 **Crisp Agent Thinking**: Each agent generates crisp, structured reasoning bullets rather than messy prompt dumps.
- 📑 **Executive-Grade Travel Dossier**: Publication-ready Markdown dossier including Flight Intelligence, Curated Stays, Climate Advisory, Day-by-Day Flow, Itemized Budget Table, and Pro Traveler Safety Tips.
---


## 🚀 Features

- 🤖 **4-agent orchestration** via LangGraph's `StateGraph`
- 🧠 **Fast LLM inference** with Groq's `openai/gpt-oss-20b`
- 🔍 **Live web search** for hotels via Tavily
- ✈️ **Real flight data** via AviationStack
- 💾 **Persistent memory** — PostgreSQL checkpointing keeps trip context per user (`thread_id`)
- 📊 **Live streaming UI** — Streamlit shows each agent's progress in real time
- 📥 **Downloadable itinerary** — auto-saves and exports the final plan as Markdown

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Orchestration | [LangGraph](https://github.com/langchain-ai/langgraph) |
| LLM | Groq API — `openai/gpt-oss-20b` |
| Web Search | Tavily API |
| Flight Data | AviationStack API |
| Memory / Persistence | PostgreSQL + `langgraph-checkpoint-postgres` |
| Frontend | Streamlit |
| Language | Python 3.10+ |

---

## 📁 Project Structure

```
AI-Travel-Planning-System-using-LangGraph/
├── main.py                  # Graph definition, agents, checkpointer setup, CLI entrypoint
├── frontend.py               # Streamlit web UI
├── tools/
│   ├── flight_tool.py         # AviationStack flight search
│   └── tavily_tool.py         # Tavily hotel/web search
├── travel_plans/              # Auto-saved generated itineraries (created at runtime)
├── requirements.txt
├── .env                       # API keys & DB connection string (not committed)
└── README.md
```

---

## ✅ Prerequisites

- Python 3.10+
- PostgreSQL installed and running locally (or a hosted instance, e.g. Supabase)
- Free API keys for:
  - [Groq](https://console.groq.com)
  - [Tavily](https://tavily.com)
  - [AviationStack](https://aviationstack.com)

---

## ⚙️ Installation

### 1. Clone the repository
```bash
git clone https://github.com/codewithaarohi/AI-Travel-Planning-System-using-LangGraph.git
cd AI-Travel-Planning-System-using-LangGraph
```

### 2. Create and activate a virtual environment

**Create:**
```bash
python -m venv langgraph_env3
```

**Activate — Windows:**
```bash
langgraph_env3\Scripts\activate
```

**Activate — macOS / Linux:**
```bash
source langgraph_env3/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

<details>
<summary>requirements.txt contents</summary>

```
langgraph
langchain
langchain-openai
langchain-groq
langchain-community
langchain-tavily
psycopg[binary]
psycopg_pool
langgraph-checkpoint-postgres
python-dotenv
tavily-python
requests
streamlit
```
</details>

### 4. Set up PostgreSQL

Create a database for checkpoint storage:
```sql
CREATE DATABASE langgraph_memory_demo;
```
> No manual table creation needed — `PostgresSaver.setup()` in `main.py` automatically creates the required checkpoint tables on first run.

### 5. Configure environment variables

Create a `.env` file in the project root:
```env
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
AVIATIONSTACK_API_KEY=your_aviationstack_api_key
DATABASE_URL=postgresql://postgres:your_password@localhost:5432/langgraph_memory_demo
```

---

## ▶️ Running the App

**CLI mode** (tests the agent pipeline directly in the terminal):
```bash
python main.py
```

**Web UI (Streamlit):**
```bash
streamlit run frontend.py
```
Then open **http://localhost:8501** in your browser.

---

## 💬 Example Query

```
Plan a complete 7-day Japan trip including flights, hotels and sightseeing under ₹2 lakhs.
```

The app will stream live results from each agent — flights, hotels, itinerary — and finish with a complete, downloadable travel plan.

---

## 🧠 How Memory Works

Each user session is tied to a `thread_id`. LangGraph's `PostgresSaver` checkpoints the full graph state after every node execution, keyed by that `thread_id`. This means:
- The same user can return later and the assistant retains prior trip context
- State survives app restarts, since it lives in PostgreSQL, not in memory

---

## 🩹 Troubleshooting

| Issue | Fix |
|---|---|
| `ImportError: cannot import name 'tavily_search'` | Ensure `tools/tavily_tool.py` actually defines a function named `tavily_search`, and that `tools/` contains an `__init__.py` file so it's recognized as a package. Restart the Streamlit server after any edits — it doesn't hot-reload changed function signatures. |
| `psycopg.OperationalError: connection refused` | PostgreSQL isn't running, or the port in `DATABASE_URL` is wrong |
| `password authentication failed` | Wrong password or database name in `DATABASE_URL` |
| Empty flight/hotel results | Check API keys are valid and not rate-limited (free tiers have low limits) |
| `ModuleNotFoundError` | You're not inside the activated venv — reactivate and re-run `pip install -r requirements.txt` |

---

## 🔮 Possible Improvements

- Parallelize Flight Agent and Hotel Agent (they're independent, so run concurrently instead of sequentially)
- Add retry/error handling around external API calls
- Add Pydantic schema validation on LLM outputs
- Add RAG-based memory (pgvector) for semantic recall across past trips
- Add user authentication (e.g., Supabase Auth) for multi-user history

---

## 📜 License

This project is open-sourced for educational purposes. Check the repository for license details.

---

## 🙌 Credits

Built by [codewithaarohi](https://github.com/codewithaarohi) using LangGraph, Groq, Tavily, and AviationStack.