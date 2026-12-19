"""
mcp_client.py — MCP connectivity for Wanderly (resilient edition).

Connects to three MCP servers (Tavily hotels, AviationStack flights, custom
Weather) and exposes thin async helpers used by the agents. Tool discovery is
fault-isolated: if one server fails to start, the others still work, so the app
degrades gracefully instead of failing wholesale.
"""

import os
import sys
import asyncio
from pathlib import Path

from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv(override=True)
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
AVIATION_STACK_API_KEY = os.getenv("AVIATIONSTACK_API_KEY")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

BASE_DIR = Path(__file__).resolve().parent
aviation_python = BASE_DIR / "aviationstack-mcp" / ".venv" / "Scripts" / "python.exe"
if not aviation_python.exists():
    aviation_python = Path(sys.executable)
weather_script = str(BASE_DIR / "custom_weather_mcp_server.py")

client = MultiServerMCPClient({
    "tavily": {
        "transport": "streamable_http",
        "url": f"https://mcp.tavily.com/mcp/?tavilyApiKey={TAVILY_API_KEY}",
    },
    "aviationstack": {
        "transport": "stdio",
        "command": str(aviation_python),
        "args": ["-m", "aviationstack_mcp", "mcp", "run"],
        "env": {"AVIATION_STACK_API_KEY": AVIATION_STACK_API_KEY or ""},
    },
    "weather": {
        "transport": "stdio",
        "command": sys.executable,
        "args": [weather_script],
        "env": {"OPENWEATHER_API_KEY": OPENWEATHER_API_KEY or ""},
    },
})

_SERVERS = ["tavily", "weather", "aviationstack"]
_tools_by_name: dict = {}
_discovered = False


async def _discover_tools() -> dict:
    """Discover MCP tools once, isolating failures per server."""
    global _tools_by_name, _discovered
    if _discovered:
        return _tools_by_name

    collected, per_server_ok = {}, False
    for name in _SERVERS:
        try:
            tools = await client.get_tools(server_name=name)  # per-server (newer adapters)
            for t in tools:
                collected[t.name] = t
            per_server_ok = True
        except TypeError:
            per_server_ok = False
            break  # this version lacks server_name; fall back to combined
        except Exception as e:
            print(f"[mcp] server '{name}' unavailable, skipping: {e}")

    if not per_server_ok and not collected:
        try:
            for t in await client.get_tools():
                collected[t.name] = t
        except Exception as e:
            print(f"[mcp] combined tool discovery failed: {e}")

    _tools_by_name = collected
    _discovered = True
    if collected:
        print("[mcp] tools ready:", ", ".join(sorted(collected)))
    else:
        print("[mcp] no MCP tools available — agents will use built-in fallbacks.")
    return collected


def _get(name: str):
    return _tools_by_name.get(name)


# ── Hotels (Tavily) ─────────────────────────────────────────────────────────
async def tavily_mcp_search(query: str):
    await _discover_tools()
    tool = _get("tavily_search")
    if not tool:
        return f"(Live hotel search unavailable) Curated stays in: {query}"
    return await tool.ainvoke({"query": query})


# ── Flights (AviationStack) ─────────────────────────────────────────────────
async def aviation_mcp_call(tool_name: str, tool_args: dict = None):
    await _discover_tools()
    tool = _get(tool_name)
    if not tool:
        return f"{tool_name} tool not available"
    return await tool.ainvoke(tool_args or {})


async def aviation_airports_airlines():
    """Fetch airports + airlines concurrently; never raises."""
    await _discover_tools()
    ap, al = _get("list_airports"), _get("list_airlines")
    results = await asyncio.gather(
        ap.ainvoke({}) if ap else _const("Airport data unavailable"),
        al.ainvoke({}) if al else _const("Airline data unavailable"),
        return_exceptions=True,
    )
    airports = results[0] if not isinstance(results[0], Exception) else "Airport data unavailable"
    airlines = results[1] if not isinstance(results[1], Exception) else "Airline data unavailable"
    return airports, airlines


async def get_airports():
    return (await aviation_airports_airlines())[0]


async def get_airlines():
    return (await aviation_airports_airlines())[1]


# ── Weather (custom server) ─────────────────────────────────────────────────
async def weather_bundle(city: str):
    """Fetch current weather + forecast concurrently; never raises."""
    await _discover_tools()
    cw, fc = _get("get_current_weather"), _get("get_forecast")
    results = await asyncio.gather(
        cw.ainvoke({"city": city}) if cw else _const({"error": "weather unavailable"}),
        fc.ainvoke({"city": city}) if fc else _const("forecast unavailable"),
        return_exceptions=True,
    )
    current = results[0] if not isinstance(results[0], Exception) else {"error": str(results[0])}
    forecast = results[1] if not isinstance(results[1], Exception) else {"error": str(results[1])}
    return current, forecast


async def weather_mcp_search(city: str):
    return (await weather_bundle(city))[0]


async def forecast_mcp_search(city: str):
    return (await weather_bundle(city))[1]


async def _const(value):
    return value


# ══════════════════════════════════════════════════════════════════════════
#  DESTINATION EXTRACTOR  (regex/map first; LLM only as last resort)
# ══════════════════════════════════════════════════════════════════════════
import re
from langchain_groq import ChatGroq

_dest_llm = None


def _get_dest_llm():
    global _dest_llm
    if _dest_llm is None:
        try:
            _dest_llm = ChatGroq(model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
                                 max_tokens=20, temperature=0.0, timeout=8, max_retries=1)
        except Exception:
            _dest_llm = None
    return _dest_llm


DESTINATION_MAP = {
    "japan": "Japan", "tokyo": "Tokyo", "kyoto": "Kyoto", "osaka": "Osaka",
    "bali": "Bali", "paris": "Paris", "france": "France", "dubai": "Dubai",
    "uae": "Dubai", "singapore": "Singapore", "thailand": "Thailand",
    "bangkok": "Bangkok", "phuket": "Phuket", "london": "London",
    "rome": "Rome", "italy": "Italy", "switzerland": "Switzerland",
    "swiss": "Switzerland", "new york": "New York", "spain": "Spain",
    "barcelona": "Barcelona", "madrid": "Madrid", "greece": "Greece",
    "santorini": "Santorini", "vietnam": "Vietnam", "hanoi": "Hanoi",
    "goa": "Goa", "delhi": "Delhi", "mumbai": "Mumbai", "pune": "Pune",
    "kerala": "Kerala", "kashmir": "Kashmir", "manali": "Manali", "jaipur": "Jaipur",
    "turkey": "Turkey", "istanbul": "Istanbul", "egypt": "Egypt",
    "cairo": "Cairo", "maldives": "Maldives", "germany": "Germany",
    "amsterdam": "Amsterdam", "russia": "Russia", "moscow": "Moscow",
    "australia": "Australia", "sydney": "Sydney", "new zealand": "New Zealand",
    "iceland": "Iceland", "norway": "Norway", "hawaii": "Hawaii",
}


def extract_destination(query: str):
    cleaned = query.strip()
    lower = cleaned.lower()

    to_match = re.search(r"\bto\s+([a-zA-Z\s]+?)(?:\s+(?:\d+[\s-]day|trip|for|with|under|on|budget|via)|$)", lower)
    if to_match:
        candidate = to_match.group(1).strip().title()
        if len(candidate) >= 3 and candidate.lower() not in {"the", "a", "an", "visit", "my"}:
            return candidate

    tokens = set(re.findall(r"\b\w+\b", lower))
    for key, name in DESTINATION_MAP.items():
        if key in tokens:
            return name

    llm = _get_dest_llm()
    if llm:
        try:
            prompt = f"Extract only the destination city or country from this query:\n{query}\nReturn only the destination name."
            res = llm.invoke(prompt).content.strip().split("\n")[0].strip(". ")
            return res or "Destination"
        except Exception:
            pass
    return "Destination"
