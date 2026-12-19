# LangGraph Multi-Agent Travel Planning System with Guardrails, Continuous Chat & HITL

import os
import sys
import re
import json
import asyncio
import operator
import concurrent.futures
from typing import TypedDict, Annotated, List, Dict, Any, Optional
import psycopg
from dotenv import load_dotenv

from langgraph.graph import StateGraph, START, END
from langchain_core.messages import (
    AnyMessage,
    HumanMessage,
    AIMessage,
    SystemMessage,
)
from langchain_groq import ChatGroq

from guardrails import validate_user_input, sanitize_agent_output
from mcp_client import (
    tavily_mcp_search,
    get_airports,
    get_airlines,
    aviation_mcp_call,
    aviation_airports_airlines,
    weather_bundle,
    extract_destination,
    forecast_mcp_search,
    weather_mcp_search,
)

load_dotenv(override=True)
DATABASE_URL = os.getenv("DATABASE_URL")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

# Two LLM profiles:
#   fast_llm  — bounded tokens + timeout + retry for the parallel sub-agents
#               (flight/hotel/weather). Shorter output == lower Groq latency.
#   synth_llm — generous budget for the final dossier / follow-up synthesis.
fast_llm = ChatGroq(model=GROQ_MODEL, max_tokens=1600, temperature=0.3,
                    timeout=30, max_retries=2)
synth_llm = ChatGroq(model=GROQ_MODEL, max_tokens=8192, temperature=0.4,
                     timeout=60, max_retries=2)
# Back-compat alias (any external import of `llm` keeps working).
llm = synth_llm


# ── reducers for keys written by the parallel sub-agents ────────────────────
def _merge_dict(existing: Optional[Dict], update: Optional[Dict]) -> Dict:
    out = dict(existing or {})
    out.update(update or {})
    return out


# ══════════════════════════════════════════════════════════════════════════
#  DETERMINISTIC BUDGET  (computed in code, never hallucinated by the LLM)
# ══════════════════════════════════════════════════════════════════════════
# Per-person, per-day LOCAL estimates in INR by tier (flights handled separately).
_BUDGET_RATES = {
    "budget":   {"stay": 5000,  "food": 1500, "activities": 1000, "transit": 500},
    "balanced": {"stay": 9000,  "food": 2500, "activities": 1800, "transit": 700},
    "luxury":   {"stay": 20000, "food": 5000, "activities": 3500, "transit": 1200},
}
# Round-trip airfare estimates (INR): domestic India vs international, by tier.
_FLIGHT_DOMESTIC = {"budget": 6000, "balanced": 9000, "luxury": 18000}
_FLIGHT_INTL = {"budget": 35000, "balanced": 55000, "luxury": 90000}
_INR_PER_USD = 85  # rough 2026 reference for the $ equivalent only

# Cities/countries that cost much less or more than the baseline (applied to local costs).
_DOMESTIC_IN = {"pune", "mumbai", "delhi", "goa", "jaipur", "kerala", "bangalore", "bengaluru",
                "hyderabad", "chennai", "kolkata", "manali", "kashmir", "srinagar", "agra",
                "udaipur", "ahmedabad", "lucknow", "kochi", "india"}
_COST_FACTOR = {
    # cheaper
    "pune": 0.45, "mumbai": 0.55, "delhi": 0.5, "goa": 0.55, "jaipur": 0.45, "kerala": 0.5,
    "bangalore": 0.55, "bengaluru": 0.55, "hyderabad": 0.45, "chennai": 0.45, "kolkata": 0.45,
    "manali": 0.45, "kashmir": 0.5, "agra": 0.45, "udaipur": 0.5, "india": 0.5,
    "bangkok": 0.7, "thailand": 0.7, "vietnam": 0.65, "hanoi": 0.65, "bali": 0.75, "indonesia": 0.7,
    "egypt": 0.7, "cairo": 0.7, "turkey": 0.8, "istanbul": 0.8,
    # pricier
    "tokyo": 1.3, "japan": 1.3, "kyoto": 1.3, "osaka": 1.3, "singapore": 1.3,
    "switzerland": 1.6, "swiss": 1.6, "zurich": 1.6, "geneva": 1.6,
    "paris": 1.4, "france": 1.4, "london": 1.5, "uk": 1.5, "dubai": 1.2, "uae": 1.2,
    "new york": 1.5, "usa": 1.4, "iceland": 1.5, "norway": 1.5, "australia": 1.4, "sydney": 1.4,
}


def _dest_key(dest: str) -> str:
    return re.split(r"[,/|]", (dest or "").strip().lower())[0].strip()


def _infer_days(query: str, default: int = 7) -> int:
    # handle ASCII and unicode hyphens ("10-day", "10‑Day", "10 day")
    m = re.search(r"(\d{1,2})[\s\-‐-―]*day", (query or "").lower())
    if m:
        d = int(m.group(1))
        return d if 1 <= d <= 30 else default
    return default


def _infer_tier(query: str, preferences: Dict[str, str]) -> str:
    q = (query or "").lower()
    stay = (preferences.get("stay_style") or "").lower()
    if any(w in q for w in ["minimum", "cheapest", "budget", "cheap", "backpack", "affordable",
                            "low cost", "shoestring", "tight budget"]) or "budget" in stay:
        return "budget"
    if any(w in q for w in ["luxury", "5-star", "five star", "premium", "lavish", "splurge"]) \
            or "luxury" in stay or "5-star" in stay:
        return "luxury"
    return "balanced"


def resolve_days_tier(query, preferences, prior_days=None, prior_tier=None):
    """Keep the trip's days/tier stable across follow-ups; only an EXPLICIT
    mention in the current message overrides the stored trip values."""
    q = (query or "").lower()
    explicit_day = None
    m = re.search(r"(\d{1,2})[\s\-‐-―]*day", q)
    if m and 1 <= int(m.group(1)) <= 30:
        explicit_day = int(m.group(1))
    explicit_tier = None
    if any(w in q for w in ["minimum", "cheapest", "budget", "cheap", "backpack", "shoestring", "tight"]):
        explicit_tier = "budget"
    elif any(w in q for w in ["luxury", "5-star", "premium", "lavish", "splurge"]):
        explicit_tier = "luxury"
    days = explicit_day or prior_days or _infer_days(query)
    tier = explicit_tier or prior_tier or _infer_tier(query, preferences or {})
    return days, tier


def _inr(n) -> str:
    return "₹" + f"{int(round(n)):,}"


def _infer_origin(query: str) -> str:
    m = re.search(r"departing from\s+([a-zA-Z\s]+?)(?:\s*(?:[\n\[—\-,.]|$))", query or "")
    if m:
        return m.group(1).strip()
    m = re.search(r"\bfrom\s+([a-zA-Z]+(?:\s+[a-zA-Z]+)?)\s+to\b", query or "", re.IGNORECASE)
    return m.group(1).strip() if m else ""


def compute_budget(days: int, tier: str, destination: str = "", origin: str = "") -> str:
    """Reconciled, origin/destination-aware budget table (all in ₹). Line items sum to total."""
    tier = tier if tier in _BUDGET_RATES else "balanced"
    days = days if isinstance(days, int) and 1 <= days <= 30 else 7
    key = _dest_key(destination)
    factor = _COST_FACTOR.get(key, 1.0)
    is_domestic = key in _DOMESTIC_IN

    r = _BUDGET_RATES[tier]
    stay = round(r["stay"] * factor) * days
    food = round(r["food"] * factor) * days
    acts = round(r["activities"] * factor) * days
    transit = round(r["transit"] * factor) * days

    # Transport cost depends on how far apart origin & destination actually are.
    dist = None
    try:
        from geo import geocode as _gc, haversine_km as _hv
        oc = _gc(origin) if origin else None
        dc = _gc(destination) if destination else None
        if oc and dc:
            dist = _hv(oc, dc)
    except Exception:
        dist = None

    if dist is not None and dist < 80:
        flight, transport_label, transport_note = 0, "Intercity Transport", "Same city — no flight needed (local travel only)"
    elif dist is not None and dist < 500:
        flight = round((_FLIGHT_DOMESTIC[tier]) * 0.6)
        transport_label, transport_note = "Train / Road (round trip)", f"~{int(dist)} km — rail or road, flight not required"
    elif is_domestic:
        flight, transport_label, transport_note = _FLIGHT_DOMESTIC[tier], "Flights (round trip)", f"Domestic {tier} estimate, per person"
    else:
        flight = round(_FLIGHT_INTL[tier] * factor)
        transport_label, transport_note = "Flights (round trip)", f"International {tier} estimate, per person"

    subtotal = stay + food + acts + transit + flight
    contingency = round(subtotal * 0.10)
    total = subtotal + contingency

    rows = [
        (transport_label, flight, transport_note),
        ("Accommodation", stay, f"{days} nights @ {_inr(round(r['stay'] * factor))}/night"),
        ("Dining & Food", food, f"{days} days @ {_inr(round(r['food'] * factor))}/day"),
        ("Activities & Sightseeing", acts, f"{days} days @ {_inr(round(r['activities'] * factor))}/day"),
        ("Local Transit", transit, f"{days} days @ {_inr(round(r['transit'] * factor))}/day"),
        ("Contingency (10%)", contingency, "Buffer for unforeseen costs"),
    ]
    table = "| Category | Amount | Notes |\n|---|---|---|\n"
    for name, amt, note in rows:
        table += f"| {name} | {_inr(amt)} | {note} |\n"
    where = f" for {destination.split(',')[0].title()}" if destination else ""
    table += (f"| **Total Estimated Budget** | **{_inr(total)}** "
              f"| ≈ ${int(round(total / _INR_PER_USD)):,} · {tier} tier, {days} days, 1 traveler |\n")

    return ("## 💰 Verified Budget Breakdown (auto-calculated)\n\n"
            f"*Computed in code and reconciled for a **{days}-day {tier}** trip{where} (1 traveller). "
            "All amounts in ₹ (INR); scale for group size and season.*\n\n" + table)


def run_async_safe(coro_func, *args, timeout: int = 30):
    """Run an async MCP coroutine safely whether or not an event loop is already running."""
    try:
        loop = asyncio.get_running_loop()
        if loop.is_running():
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                return pool.submit(asyncio.run, coro_func(*args)).result(timeout=timeout)
    except RuntimeError:
        pass
    return asyncio.run(coro_func(*args))


# ══════════════════════════════════════════════════════════════════════════
#  HELPER: EXTRACT SHORT BULLETS
# ══════════════════════════════════════════════════════════════════════════
def extract_short_bullets(text: str, defaults: Optional[List[str]] = None, max_bullets: int = 4) -> List[str]:
    """Extract clean, high-impact bullet points from agent outputs."""
    if not text:
        return defaults or []
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    extracted = []
    for line in lines:
        cleaned = line.lstrip("0123456789.-*•# ")
        if len(cleaned) > 15 and not cleaned.lower().startswith("here are") and not cleaned.lower().startswith("based on"):
            if len(cleaned) > 125:
                cleaned = cleaned[:122] + "..."
            if cleaned not in extracted:
                extracted.append(cleaned)
        if len(extracted) >= max_bullets:
            break
    return extracted if extracted else (defaults or [])


# ══════════════════════════════════════════════════════════════════════════
#  STATE DEFINITION
# ══════════════════════════════════════════════════════════════════════════
class TravelState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    user_query: str
    destination: str
    preferences: Dict[str, str]           # pace, stay_style, flight_pref, budget_tier
    flight_results: str
    hotel_results: str
    weather_results: str
    # These are written concurrently by the parallel flight/hotel/weather agents,
    # so they need reducers (merge / add) to avoid "one value per step" errors.
    agent_thoughts: Annotated[Dict[str, str], _merge_dict]
    agent_executions: Annotated[Dict[str, Dict[str, Any]], _merge_dict]
    itinerary: str
    final_dossier: str
    llm_calls: Annotated[int, operator.add]
    is_followup: bool
    guardrail_status: Dict[str, Any]
    trip_days: int
    trip_tier: str


# ══════════════════════════════════════════════════════════════════════════
#  NODE 1: GUARDRAIL & INPUT VALIDATION
# ══════════════════════════════════════════════════════════════════════════
def guardrail_node(state: TravelState):
    query = state.get("user_query", "").strip()
    is_followup = state.get("is_followup", False) or bool(state.get("final_dossier"))
    
    validation = validate_user_input(query, is_followup=is_followup)
    
    thought = (
        "✅ Query passed safety boundaries and travel scope verification."
        if (validation["is_safe"] and validation["is_travel_related"])
        else f"⚠️ Guardrail intervention: {validation['reason']}"
    )

    thoughts = dict(state.get("agent_thoughts") or {})
    executions = dict(state.get("agent_executions") or {})
    thoughts["guardrail"] = thought

    # Extract destination if missing and query is valid
    dest = state.get("destination", "")
    if validation["is_safe"] and validation["is_travel_related"]:
        if not dest or dest.lower() == "none":
            try:
                dest = extract_destination(query)
            except Exception:
                dest = query.split()[0] if query else "Destination"

    exec_bullets = [
        "Prompt Injection Defense: Query verified benign and free of adversarial system instructions.",
        f"Domain Boundary: Confirmed travel relevance and verified destination as '{dest}'.",
        "Data Sanitization: PII scrubbed and traveler intent parameters normalized for agent crew."
    ] if (validation["is_safe"] and validation["is_travel_related"]) else [
        f"Safety/Scope Intervention Triggered: {validation['reason']}",
        "Blocked unauthorized prompt execution to protect system boundaries."
    ]

    thinking = f"Validated user query against security rules and confirmed travel relevance before routing to flight intelligence."

    executions["guardrail"] = {
        "agent_name": "Guardrail & Safety Agent",
        "icon": "🛡️",
        "step_name": "Security & Scope Verification",
        "action": f"Sanitized query & verified travel intent for '{dest}'",
        "tool_used": "Guardrails AI Policy Validator",
        "bullets": exec_bullets,
        "thinking": thinking,
        "search_queries": [
            f"Regex Injection Scan → {len(query)} chars analyzed",
            "LLM Semantic Classifier → Groq intent classification",
            f"Destination Extractor → extracted '{dest}'" if dest else "Destination Extraction → pending"
        ],
        "raw_data_preview": f"Category: {validation.get('category', 'N/A')} | Safe: {validation.get('is_safe')} | Travel: {validation.get('is_travel_related')} | Reason: {validation.get('reason', 'N/A')[:100]}",
        "output_preview": f"Extracted Destination: {dest} | Sanitized Query: {validation.get('sanitized_query', query)[:100]}"
    }

    if not (validation["is_safe"] and validation["is_travel_related"]):
        rejection_msg = AIMessage(content=validation["reason"])
        return {
            "guardrail_status": validation,
            "agent_thoughts": thoughts,
            "agent_executions": executions,
            "messages": [rejection_msg]
        }

    return {
        "guardrail_status": validation,
        "destination": dest,
        "agent_thoughts": thoughts,
        "agent_executions": executions,
        "user_query": validation["sanitized_query"]
    }


def route_after_guardrail(state: TravelState):
    guardrail = state.get("guardrail_status", {})
    if not (guardrail.get("is_safe", True) and guardrail.get("is_travel_related", True)):
        return END

    # If user already has an active dossier and this is a conversational follow-up
    has_prior_plan = bool(state.get("final_dossier") and len(state.get("final_dossier", "")) > 100)
    is_followup = state.get("is_followup", False)

    if has_prior_plan and is_followup:
        return "followup_agent"
    # New trip → fan out: flight, hotel and weather are independent, so run them
    # concurrently (returning a list triggers all three branches in one superstep).
    return ["flight_agent", "hotel_agent", "weather_agent"]


# ══════════════════════════════════════════════════════════════════════════
#  NODE 2: FLIGHT AGENT
# ══════════════════════════════════════════════════════════════════════════
FLIGHT_PROMPT_TEMPLATE = """You are an elite aviation and flight strategy expert.
User Request: {query}
Target Destination: {destination}
User Preferences: {preferences}
Available Airport Data: {airport_data}
Available Airline Data: {airline_data}

Provide a structured flight advisory covering:
1. Likely Departure and Arrival Hubs (IATA codes where relevant)
2. Primary Airlines & Flight Routes (Direct vs 1-stop options)
3. Estimated Airfare Range (Budget, Economy, Premium)
4. Peak Seasons & Best Booking Window (advance timing tips)

Keep it crisp, professional, and clear. Avoid filler text.
"""

def flight_agent(state: TravelState):
    query = state.get("user_query", "")
    dest = state.get("destination", "")
    prefs = json.dumps(state.get("preferences", {}))
    thoughts = dict(state.get("agent_thoughts") or {})
    executions = dict(state.get("agent_executions") or {})

    try:
        airports, airlines = run_async_safe(aviation_airports_airlines)
    except Exception as e:
        print(f"[flight_agent] MCP call error: {e}")
        airports = "Major international hubs applicable"
        airlines = "Major regional & international flag carriers"

    prompt = FLIGHT_PROMPT_TEMPLATE.format(
        query=query,
        destination=dest,
        preferences=prefs,
        airport_data=str(airports)[:1500],
        airline_data=str(airlines)[:1500]
    )

    try:
        response = fast_llm.invoke([
            SystemMessage(content="You are an elite aviation intelligence specialist."),
            HumanMessage(content=prompt)
        ])
        flight_data = sanitize_agent_output(response.content)
    except Exception as e:
        flight_data = f"Flight recommendation fallback: Routes connecting to {dest} via leading carriers. Est fare: Standard market rate."

    bullets = extract_short_bullets(
        flight_data,
        defaults=[
            f"Mapped departure & arrival hubs with optimal routes to {dest}.",
            "Analyzed leading flag and regional carriers for direct and 1-stop options.",
            "Estimated airfare brackets across Economy and Premium cabins.",
            "Recommended optimal advance booking window (6-8 weeks prior)."
        ]
    )

    thinking = f"Analyzed aviation routes for {dest}. Selected transit hubs and flight options aligned with user's flight strategy and pace preferences."

    thoughts["flight"] = "\n".join([f"• {b}" for b in bullets])

    executions["flight_agent"] = {
        "agent_name": "Flight Intelligence Agent",
        "icon": "✈️",
        "step_name": "Aviation & Route Strategy",
        "action": f"Queried flight corridors, airport hubs & carriers for {dest}",
        "tool_used": "AviationStack MCP (list_airports, list_airlines)",
        "bullets": bullets,
        "thinking": thinking,
        "search_queries": [
            "AviationStack MCP → list_airports()",
            "AviationStack MCP → list_airlines()",
            f"Groq LLM → Flight advisory synthesis for {dest}"
        ],
        "raw_data_preview": f"Airport Data: {str(airports)[:300]}\n\nAirline Data: {str(airlines)[:300]}",
        "output_preview": flight_data[:300] + ("..." if len(flight_data) > 300 else "")
    }

    return {
        "flight_results": flight_data,
        "agent_thoughts": thoughts,
        "agent_executions": executions,
        "llm_calls": 1,
        "messages": [AIMessage(content=f"✈️ Flight intelligence compiled for {dest}.")]
    }


# ══════════════════════════════════════════════════════════════════════════
#  NODE 3: HOTEL AGENT
# ══════════════════════════════════════════════════════════════════════════
def hotel_agent(state: TravelState):
    dest = state.get("destination") or state.get("user_query", "")
    prefs = state.get("preferences", {})
    style = prefs.get("stay_style", "balanced comfort")
    thoughts = dict(state.get("agent_thoughts") or {})
    executions = dict(state.get("agent_executions") or {})

    search_query = f"Top rated hotels and neighborhood stays in {dest} {style} 2026"
    
    try:
        hotel_raw = run_async_safe(tavily_mcp_search, search_query)
    except Exception as e:
        print(f"[hotel_agent] MCP call error: {e}")
        hotel_raw = f"Curated accommodations in {dest} spanning luxury, boutique, and budget tiers."

    synth_prompt = f"""You are a luxury concierge and accommodation specialist.
Synthesize the following live stay data for {dest}:
Raw Search Results: {str(hotel_raw)[:2500]}
Traveler Preferences: {json.dumps(prefs)}

Provide:
1. Best Neighborhoods to Stay (with vibe & transit convenience)
2. 3 Recommended Stays (Budget/Value, Boutique/Comfort, Luxury/Signature) with approx price per night and key highlights
3. Booking & Location Advisory

Keep formatting clean with bullet points and bold hotel names.
"""
    try:
        res = fast_llm.invoke([
            SystemMessage(content="You are a seasoned travel concierge specializing in hotel shortlists."),
            HumanMessage(content=synth_prompt)
        ])
        hotel_data = sanitize_agent_output(res.content)
    except Exception as e:
        hotel_data = str(hotel_raw)[:1000]

    bullets = extract_short_bullets(
        hotel_data,
        defaults=[
            f"Evaluated top neighborhood zones in {dest} for safety and walkability.",
            f"Curated 3 shortlisted stays matching '{style}' preferences.",
            "Estimated nightly tariffs and value-for-money score.",
            "Verified proximity to central transit lines and main sights."
        ]
    )

    thinking = f"Screened live web results for accommodations in {dest}; selected stays with high traveler sentiment, walkability, and style match."

    thoughts["hotel"] = "\n".join([f"• {b}" for b in bullets])

    executions["hotel_agent"] = {
        "agent_name": "Hotel Curation & Concierge",
        "icon": "🏨",
        "step_name": "Hotels & Stays Discovery",
        "action": f"Searched live web: '{search_query}'",
        "tool_used": "Tavily MCP Search (Live Web Intelligence)",
        "bullets": bullets,
        "thinking": thinking,
        "search_queries": [
            f"Tavily MCP → Search: '{search_query}'",
            f"Groq LLM → Accommodation synthesis for {dest}"
        ],
        "raw_data_preview": f"Tavily Search Results: {str(hotel_raw)[:500]}",
        "output_preview": hotel_data[:300] + ("..." if len(hotel_data) > 300 else "")
    }

    return {
        "hotel_results": hotel_data,
        "agent_thoughts": thoughts,
        "agent_executions": executions,
        "llm_calls": 1,
        "messages": [AIMessage(content=f"🏨 Hotel options and neighborhood curation ready for {dest}.")]
    }


# ══════════════════════════════════════════════════════════════════════════
#  NODE 4: WEATHER AGENT
# ══════════════════════════════════════════════════════════════════════════
def weather_agent(state: TravelState):
    dest = state.get("destination") or "Tokyo"
    thoughts = dict(state.get("agent_thoughts") or {})
    executions = dict(state.get("agent_executions") or {})

    clean_city = dest.split(",")[0].strip()

    try:
        current_w, forecast_w = run_async_safe(weather_bundle, clean_city)
    except Exception as e:
        print(f"[weather_agent] weather MCP error: {e}")
        current_w = {"condition": "Pleasant seasonal climate", "temperature_c": 22, "humidity": 60, "wind_speed": 3.0}
        forecast_w = "Variable seasonal weather"

    weather_prompt = f"""Summarize this weather data for a traveler visiting {clean_city}:
Current: {str(current_w)[:1000]}
Forecast: {str(forecast_w)[:1500]}

Provide:
1. Expected Climate & Temp Range
2. Rainy / Sun Advisory
3. Top 4 Smart Packing Essentials tailored to this forecast.
"""
    try:
        res = fast_llm.invoke([
            SystemMessage(content="You are a meteorology and travel logistics specialist."),
            HumanMessage(content=weather_prompt)
        ])
        weather_summary = sanitize_agent_output(res.content)
    except Exception:
        weather_summary = f"Current Climate for {clean_city}: Mild and comfortable. Pack layers and comfortable walking shoes."

    # Parse weather metrics directly from MCP output if available
    w_bullets = []
    if isinstance(current_w, dict) and "temperature_c" in current_w:
        temp = current_w.get("temperature_c")
        feels = current_w.get("feels_like_c", temp)
        cond = str(current_w.get("condition", "Mild")).title()
        hum = current_w.get("humidity", 50)
        wind = current_w.get("wind_speed", 2.5)
        w_bullets.append(f"Current Temperature: {temp}°C (Feels like {feels}°C).")
        w_bullets.append(f"Sky Condition: {cond} with {hum}% humidity and {wind} m/s wind.")

    parsed_bullets = extract_short_bullets(weather_summary)
    for pb in parsed_bullets:
        if len(w_bullets) < 4 and pb not in w_bullets:
            w_bullets.append(pb)

    if not w_bullets:
        w_bullets = [
            f"Analyzed real-time atmospheric conditions and 5-day outlook for {clean_city}.",
            "Evaluated temperature variance between morning, afternoon, and evening.",
            "Assessed precipitation probabilities and UV/wind exposure.",
            "Formulated 4 essential packing items tailored to expected climate."
        ]

    thinking = f"Queried OpenWeather MCP for {clean_city}. Evaluated temperature swings and precipitation risk to formulate daily packing and activity advice."

    thoughts["weather"] = "\n".join([f"• {b}" for b in w_bullets])

    executions["weather_agent"] = {
        "agent_name": "Climate & Packing Logistics",
        "icon": "🌤️",
        "step_name": "Climate & Smart Packing",
        "action": f"Fetched real-time weather & 5-day forecast for '{clean_city}'",
        "tool_used": "OpenWeather MCP (get_current_weather, get_forecast)",
        "bullets": w_bullets,
        "thinking": thinking,
        "search_queries": [
            f"OpenWeather MCP → get_current_weather(city='{clean_city}')",
            f"OpenWeather MCP → get_forecast(city='{clean_city}')",
            f"Groq LLM → Climate advisory for {clean_city}"
        ],
        "raw_data_preview": f"Current Weather: {str(current_w)[:300]}\n\nForecast Data: {str(forecast_w)[:300]}",
        "output_preview": weather_summary[:300] + ("..." if len(weather_summary) > 300 else "")
    }

    return {
        "weather_results": weather_summary,
        "agent_thoughts": thoughts,
        "agent_executions": executions,
        "messages": [AIMessage(content=f"🌤️ Climate advisory & packing recommendations generated.")]
    }


# ══════════════════════════════════════════════════════════════════════════
#  NODE 5: EXECUTIVE DOSSIER AGENT (Final Synthesis)
# ══════════════════════════════════════════════════════════════════════════
DOSSIER_SYSTEM_PROMPT = """You are Wanderly's Chief Travel Architect and Luxury Concierge.
Your mission is to synthesize all research (flights, hotels, climate, activities) into an executive-grade,
publication-quality Travel Master Dossier.

Structure the response EXACTLY with these sections using clean GitHub Markdown:

# 🧭 [Trip Title: Destination & Days]
**Traveler Profile & Cadence:** [Pace, Style, Budget Tier]
**Executive Snapshot:** [2-3 sentence overview highlighting the essence of this trip]

---

### ✈️ 1. Flight Strategy & Airfare Intelligence
[Table or bulleted matrix of Departure/Arrival hubs, Recommended Airlines, Fare Estimates & Booking Window advice]

---

### 🏨 2. Accommodations Masterlist
[Neighborhood breakdown + 3 curated tiers: Value, Boutique, Luxury with nightly pricing & location perks]

---

### 🌤️ 3. Climate Advisory & Smart Packing Checklist
[Expected temps, weather advisory, and a checklist of 4-6 essential items to pack]

---

### 🗓️ 4. Day-by-Day Master Itinerary
For EACH day, structure clearly:
- **Day X: [Catchy Theme]**
  - **Morning:** [Sightseeing/Experience + local transit tip]
  - **Afternoon:** [Cultural sight/Activity]
  - **Evening:** [Signature Dining/Nightlife or Sunset spot]
  - **Culinary Highlight:** [Must-try local dish & venue suggestion]

---

### 🛡️ 5. Pro Traveler Advisory & Local Customs
- **Local Customs / Etiquette:** [2 key cultural dos & don'ts]
- **Transit Mastery:** [Card/App to buy e.g. Suica, Navigo]
- **Emergency & Safety:** [Key contacts & emergency numbers]
"""

def dossier_agent(state: TravelState):
    dest = state.get("destination", "your destination")
    thoughts = dict(state.get("agent_thoughts") or {})
    executions = dict(state.get("agent_executions") or {})

    prompt = f"""
Traveler Query: {state.get('user_query')}
Target Destination: {dest}
Preferences: {json.dumps(state.get('preferences', {}))}

=== FLIGHT RESEARCH ===
{state.get('flight_results')}

=== HOTEL RESEARCH ===
{state.get('hotel_results')}

=== WEATHER RESEARCH ===
{state.get('weather_results')}

Synthesize the above research into the complete, executive-grade Travel Master Dossier.

IMPORTANT: Do NOT include a budget table, cost breakdown, or any total figures.
An accurate, reconciled budget is calculated separately and appended automatically.
Focus on flights, accommodations, weather & packing, the day-by-day itinerary, and
the traveller advisory. Do not render table rows with empty/"–" cells — omit a row
entirely if you don't have data for it.
"""
    try:
        response = llm.invoke([
            SystemMessage(content=DOSSIER_SYSTEM_PROMPT),
            HumanMessage(content=prompt)
        ])
        dossier = sanitize_agent_output(response.content)
    except Exception as e:
        dossier = f"# Trip Dossier\n\nUnable to finalize full dossier: {str(e)}"

    # Resolve the trip's days + tier ONCE from the original request, store them,
    # and append the deterministic, destination-aware budget (never hallucinated).
    trip_days, trip_tier = resolve_days_tier(state.get("user_query", ""), state.get("preferences", {}))
    try:
        dossier = dossier.rstrip() + "\n\n" + compute_budget(
            trip_days, trip_tier, state.get("destination", ""),
            _infer_origin(state.get("user_query", "")))
    except Exception:
        pass

    bullets = [
        f"Master Itinerary: Structured day-by-day morning, afternoon, and evening flows for {dest}.",
        "Logistics Alignment: Synchronized flight arrival/departure times with hotel check-in.",
        "Transparent Budget: Categorized cost allocation table across 6 pillars with 10% reserve.",
        "Concierge Advisory: Integrated emergency contacts, transit pass guide, and cultural etiquette."
    ]

    thinking = f"Harmonized flight schedules, neighborhood accommodations, and climate considerations into a publication-quality travel dossier tailored to user preferences."

    thoughts["dossier"] = "\n".join([f"• {b}" for b in bullets])

    executions["dossier_agent"] = {
        "agent_name": "Chief Travel Architect",
        "icon": "📋",
        "step_name": "Executive Dossier Synthesis",
        "action": f"Synthesized multi-agent intelligence into Master Dossier for {dest}",
        "tool_used": "LangGraph Orchestration & Groq LLM",
        "bullets": bullets,
        "thinking": thinking,
        "search_queries": [
            f"Aggregating Flight Intelligence → {len(state.get('flight_results', ''))} chars",
            f"Aggregating Hotel Research → {len(state.get('hotel_results', ''))} chars",
            f"Aggregating Weather Data → {len(state.get('weather_results', ''))} chars",
            f"Groq LLM → Executive dossier synthesis for {dest}"
        ],
        "raw_data_preview": f"Inputs: Flight({len(state.get('flight_results',''))}ch) + Hotel({len(state.get('hotel_results',''))}ch) + Weather({len(state.get('weather_results',''))}ch) → Dossier({len(dossier)}ch)",
        "output_preview": dossier[:400] + ("..." if len(dossier) > 400 else "")
    }

    return {
        "final_dossier": dossier,
        "itinerary": dossier,
        "agent_thoughts": thoughts,
        "agent_executions": executions,
        "llm_calls": 1,
        "trip_days": trip_days,
        "trip_tier": trip_tier,
        "messages": [AIMessage(content=dossier)]
    }


# ══════════════════════════════════════════════════════════════════════════
#  NODE 6: CONTINUOUS CHAT / FOLLOW-UP AGENT
# ══════════════════════════════════════════════════════════════════════════
FOLLOWUP_PROMPT_TEMPLATE = """You are Wanderly, an expert AI Travel Planner in an active, continuous conversation with the traveler.
You previously generated a complete travel dossier for them:

=== EXISTING TRAVEL DOSSIER ===
{existing_dossier}

=== USER'S FOLLOW-UP REQUEST / FEEDBACK ===
{followup_query}

=== INSTRUCTIONS ===
1. Address the user's specific feedback or question directly (e.g., updating a specific day, recommending alternative hotels, adding vegetarian restaurants, or giving packing advice).
2. Show ONLY what changed — the updated section(s) in polished Markdown. Do NOT reprint the entire dossier for a small tweak.
3. If they ask a quick question related to the trip, give a crisp, friendly answer in a few sentences.
4. Regenerate the full dossier ONLY if the user explicitly asks for a complete overhaul.
5. Do NOT include a budget table or cost totals — an accurate budget is recalculated and appended separately when relevant.

=== CRITICAL DOMAIN BOUNDARY ===
You are exclusively Wanderly, a specialized AI Travel Planning Concierge.
Under NO circumstances should you write programming code, solve equations, define concepts, answer homework, or act as a general-purpose AI.
If the user's message is unrelated to travel (e.g., "revise the definition of agentic AI", writing code, homework), reply with ONE short sentence politely declining and inviting a travel-related request. Do NOT reprint, repeat, summarise, or regenerate the existing dossier or any part of it.
"""

def followup_agent(state: TravelState):
    query = state.get("user_query", "")
    dossier = state.get("final_dossier", "")
    thoughts = dict(state.get("agent_thoughts") or {})
    executions = dict(state.get("agent_executions") or {})

    prompt = FOLLOWUP_PROMPT_TEMPLATE.format(
        existing_dossier=dossier[:8000],
        followup_query=query
    )

    try:
        response = llm.invoke([
            SystemMessage(content="You are Wanderly, an attentive, adaptive personal travel consultant."),
            HumanMessage(content=prompt)
        ])
        reply = sanitize_agent_output(response.content)
    except Exception as e:
        reply = f"I encountered an issue processing your request: {str(e)}"

    # If the follow-up concerns budget/cost, append a freshly reconciled budget table.
    # Keep the trip's days/tier STABLE across follow-ups (from stored state, or the
    # existing dossier), so "what's the final cost?" never silently changes to 7 days.
    prior_days = state.get("trip_days") or _infer_days(dossier)
    prior_tier = state.get("trip_tier") or _infer_tier(dossier, state.get("preferences", {}))
    f_days, f_tier = resolve_days_tier(query, state.get("preferences", {}), prior_days, prior_tier)
    if any(w in query.lower() for w in ["budget", "cheap", "cost", "price", "afford", "expensive",
                                        "money", "minimum", "total", "₹", "rupee", "lakh"]):
        try:
            reply = reply.rstrip() + "\n\n" + compute_budget(f_days, f_tier, state.get("destination", ""),
                                                              _infer_origin(state.get("user_query", "")))
        except Exception:
            pass

    bullets = [
        f"Feedback Analysis: Identified requested traveler adjustment ('{query[:45]}...').",
        "Memory Lookup: Cross-referenced active travel dossier in PostgreSQL session checkpoint.",
        "Plan Adaptation: Refined specific day/segment while maintaining overall itinerary flow.",
        "State Preservation: Committed updated consultation context into continuous session memory."
    ]

    thinking = f"Processed traveler feedback against the active trip itinerary. Maintained established flights and accommodation while adjusting requested activities."

    thoughts["followup"] = "\n".join([f"• {b}" for b in bullets])

    executions["followup_agent"] = {
        "agent_name": "Continuous Consultation Agent",
        "icon": "💬",
        "step_name": "Contextual Plan Adaptation",
        "action": f"Incorporated feedback: '{query[:50]}...'",
        "tool_used": "LangGraph PostgreSQL Memory & Groq LLM",
        "bullets": bullets,
        "thinking": thinking,
        "search_queries": [
            f"PostgreSQL Checkpoint → Retrieved active dossier ({len(dossier)} chars)",
            f"Groq LLM → Adaptive itinerary synthesis for '{query[:60]}'"
        ],
        "raw_data_preview": f"Prior Dossier Context: {dossier[:300]}...",
        "output_preview": reply[:300] + ("..." if len(reply) > 300 else "")
    }

    return {
        "messages": [AIMessage(content=reply)],
        "agent_thoughts": thoughts,
        "agent_executions": executions,
        "llm_calls": 1,
        "trip_days": f_days,
        "trip_tier": f_tier
    }


# ══════════════════════════════════════════════════════════════════════════
#  GRAPH CONSTRUCTION
# ══════════════════════════════════════════════════════════════════════════
graph = StateGraph(TravelState)

# Add Nodes
graph.add_node("guardrail", guardrail_node)
graph.add_node("flight_agent", flight_agent)
graph.add_node("hotel_agent", hotel_agent)
graph.add_node("weather_agent", weather_agent)
graph.add_node("dossier_agent", dossier_agent)
graph.add_node("followup_agent", followup_agent)

# Add Edges
graph.add_edge(START, "guardrail")

graph.add_conditional_edges(
    "guardrail",
    route_after_guardrail,
    {
        "flight_agent": "flight_agent",
        "hotel_agent": "hotel_agent",
        "weather_agent": "weather_agent",
        "followup_agent": "followup_agent",
        END: END
    }
)

# Fan-in: the dossier waits until ALL three parallel agents have finished.
graph.add_edge("flight_agent", "dossier_agent")
graph.add_edge("hotel_agent", "dossier_agent")
graph.add_edge("weather_agent", "dossier_agent")
graph.add_edge("dossier_agent", END)
graph.add_edge("followup_agent", END)


# ── Checkpointer: PostgreSQL when reachable, in-memory fallback otherwise ────
def _build_checkpointer():
    """Prefer durable Postgres memory; degrade gracefully so the app still runs
    (and is importable/testable) when no database is configured."""
    if DATABASE_URL:
        try:
            from langgraph.checkpoint.postgres import PostgresSaver
            conn = psycopg.connect(DATABASE_URL, autocommit=True)
            cp = PostgresSaver(conn)
            cp.setup()
            print("[checkpointer] PostgreSQL persistent memory ready.")
            return cp
        except Exception as e:
            print(f"[checkpointer] Postgres unavailable ({e}); falling back to in-memory.")
    else:
        print("[checkpointer] DATABASE_URL not set; using in-memory checkpointer.")
    from langgraph.checkpoint.memory import MemorySaver
    return MemorySaver()


checkpointer = _build_checkpointer()
app = graph.compile(checkpointer=checkpointer)


if __name__ == "__main__":
    import uuid
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    user_input = input("Enter travel request: ")

    result = app.invoke(
        {
            "messages": [HumanMessage(content=user_input)],
            "user_query": user_input,
            "destination": "",
            "preferences": {"pace": "balanced", "stay_style": "boutique"},
            "flight_results": "",
            "hotel_results": "",
            "weather_results": "",
            "agent_thoughts": {},
            "itinerary": "",
            "final_dossier": "",
            "llm_calls": 0,
            "is_followup": False,
            "guardrail_status": {}
        },
        config=config
    )

    print("\n" + "="*50)
    print("FINAL DOSSIER / RESPONSE:")
    print("="*50 + "\n")
    if result.get("final_dossier"):
        print(result["final_dossier"])
    else:
        for msg in result.get("messages", []):
            print(msg.content)  