"""
Proves the new orchestration pattern used in main.py:
  - returning a list from the router fans out flight/hotel/weather in parallel
  - _merge_dict / operator.add reducers prevent the "one value per step" crash
  - the dossier (fan-in) runs exactly once, after all three complete
Uses stub nodes with artificial delays — no LLM / MCP / DB needed.
"""
import time, operator
from typing import TypedDict, Annotated, Dict, Any, Optional, List
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver


def _merge_dict(existing: Optional[Dict], update: Optional[Dict]) -> Dict:
    out = dict(existing or {}); out.update(update or {}); return out


class S(TypedDict):
    user_query: str
    flight_results: str
    hotel_results: str
    weather_results: str
    agent_executions: Annotated[Dict[str, Any], _merge_dict]
    llm_calls: Annotated[int, operator.add]
    dossier: str
    _order: Annotated[List[str], operator.add]

WORK = 0.4  # simulated latency of each sub-agent (LLM + MCP)

def guardrail(s): return {"agent_executions": {"guardrail": 1}, "_order": ["guardrail"]}
def route(s):     return ["flight", "hotel", "weather"]

def flight(s):  time.sleep(WORK); return {"flight_results": "F", "agent_executions": {"flight": 1}, "llm_calls": 1, "_order": ["flight"]}
def hotel(s):   time.sleep(WORK); return {"hotel_results": "H",  "agent_executions": {"hotel": 1},  "llm_calls": 1, "_order": ["hotel"]}
def weather(s): time.sleep(WORK); return {"weather_results": "W","agent_executions": {"weather": 1},"llm_calls": 1, "_order": ["weather"]}
def dossier(s):
    time.sleep(WORK)
    return {"dossier": f"{s['flight_results']}+{s['hotel_results']}+{s['weather_results']}",
            "agent_executions": {"dossier": 1}, "llm_calls": 1, "_order": ["dossier"]}

g = StateGraph(S)
for n, f in [("guardrail", guardrail), ("flight", flight), ("hotel", hotel), ("weather", weather), ("dossier", dossier)]:
    g.add_node(n, f)
g.add_edge(START, "guardrail")
g.add_conditional_edges("guardrail", route, {"flight": "flight", "hotel": "hotel", "weather": "weather"})
for n in ("flight", "hotel", "weather"):
    g.add_edge(n, "dossier")
g.add_edge("dossier", END)
app = g.compile(checkpointer=MemorySaver())

t = time.time()
out = app.invoke({"user_query": "trip", "agent_executions": {}, "llm_calls": 0, "_order": []},
                 config={"configurable": {"thread_id": "t1"}})
elapsed = time.time() - t

print("execution order :", out["_order"])
print("dossier output  :", out["dossier"], "(all 3 inputs present)")
print("llm_calls total :", out["llm_calls"], "(reducer summed parallel writes)")
print("agent_executions:", sorted(out["agent_executions"]))
print(f"wall time       : {elapsed:.2f}s")
seq = WORK * 5  # guardrail skipped sleep; 3 agents + dossier would be ~4*WORK sequential
print(f"sequential would be ~{WORK*4:.2f}s (4x{WORK}); parallel path ~{WORK*2:.2f}s (2x{WORK})")
assert out["dossier"] == "F+H+W", "fan-in lost data!"
assert out["llm_calls"] == 4, "reducer miscount!"
assert out["_order"].count("dossier") == 1, "dossier ran more than once!"
assert elapsed < WORK * 3, "parallelism did not happen!"
print("\nALL ASSERTIONS PASSED ✔  (fan-out parallel, fan-in once, reducers correct)")
