import os
import sys
from pathlib import Path
import asyncio

from dotenv import load_dotenv
from langchain_mcp_adapters.client import MultiServerMCPClient

#load_dotenv()
load_dotenv(override=True)
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
AVIATION_STACK_API_KEY = os.getenv("AVIATIONSTACK_API_KEY")

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

BASE_DIR = Path(__file__).resolve().parent
aviation_python = BASE_DIR / "aviationstack-mcp" / ".venv" / "Scripts" / "python.exe"
if not aviation_python.exists():
    aviation_python = Path(sys.executable)

weather_script = str(BASE_DIR / "custom_weather_mcp_server.py")

client = MultiServerMCPClient(
    {
        "tavily": {
            "transport": "streamable_http",
            "url": f"https://mcp.tavily.com/mcp/?tavilyApiKey={TAVILY_API_KEY}"
        },

        "aviationstack": {
            "transport": "stdio",
            "command": str(aviation_python),
            "args": [
                "-m",
                "aviationstack_mcp",
                "mcp",
                "run"
            ],
            "env": {
                "AVIATION_STACK_API_KEY": AVIATION_STACK_API_KEY
            }
        },

        "weather": {
            "transport": "stdio",
            "command": sys.executable,
            "args": [
                weather_script
            ],
            "env": {
                "OPENWEATHER_API_KEY": OPENWEATHER_API_KEY
            }
        }



    }

)


# tools discovery
# async def main():

#     tools = await client.get_tools()

#     print("\nAvailable MCP Tools:\n")

#     for tool in tools:
#         print(tool.name)


# async def main():
#     tools = await client.get_tools()

#     search_tool = next(
#         tool
#         for tool in tools
#         if tool.name == "tavily_search"
#     )

#     result = await search_tool.ainvoke(
#         {
#             "query": "Best hotels in Delhi"
#         }
#     )

#     print(result)

# asyncio.run(main()) 


# search_tool = None

# async def initialize_mcp():
#     global search_tool
#     if search_tool is not None:
#         return

#     tools = await client.get_tools()
#     print("\nAvailable MCP Tools:")

#     for tool in tools:
#         print(tool.name)

#     search_tool = next(
#         tool
#         for tool in tools
#         if tool.name == "tavily_search"
#     )



search_tool = None
aviation_tools = {}

async def initialize_mcp():

    global search_tool
    global aviation_tools

    if search_tool is not None and aviation_tools:
        return

    tools = await client.get_tools()

    print("\nAvailable MCP Tools:\n")

    for tool in tools:
        print(tool.name)

    search_tool = next(
        tool
        for tool in tools
        if tool.name == "tavily_search"
    )

    aviation_tools = {
        tool.name: tool
        for tool in tools
        if tool.name != "tavily_search"
    }





async def tavily_mcp_search(query: str):
    await initialize_mcp()
    result = await search_tool.ainvoke(
        {
            "query": query
        }
    )
    return result




async def aviation_mcp_call(
    tool_name: str,
    tool_args: dict = None
):
    await initialize_mcp()
    tool = aviation_tools.get(tool_name)
    if not tool:
        tools = await client.get_tools()
        tool = next((t for t in tools if t.name == tool_name), None)
    if not tool:
        return f"{tool_name} tool not available"

    result = await tool.ainvoke(tool_args or {})
    return result



async def get_airports():

    await initialize_mcp()

    tool = aviation_tools.get("list_airports")

    if not tool:
        return "Airport tool unavailable"

    result = await tool.ainvoke({})

    return result


async def get_airlines():

    await initialize_mcp()

    tool = aviation_tools.get("list_airlines")

    if not tool:
        return "Airline tool unavailable"

    result = await tool.ainvoke({})

    return result





weather_tool = None
forecast_tool = None


async def initialize_weather_tools():

    global weather_tool, forecast_tool

    if weather_tool is not None:
        return

    tools = await client.get_tools()

    weather_tool = next(
        t for t in tools
        if t.name == "get_current_weather"
    )

    forecast_tool = next(
        t for t in tools
        if t.name == "get_forecast"
    )


async def weather_mcp_search(city: str):

    await initialize_weather_tools()

    return await weather_tool.ainvoke(
        {
            "city": city
        }
    )


async def forecast_mcp_search(city: str):

    await initialize_weather_tools()

    return await forecast_tool.ainvoke(
        {
            "city": city
        }
    )




from langchain_groq import ChatGroq

# LLM
llm = ChatGroq(
    model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
)

###################################
# Destination Extractor
###################################

import re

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
    "iceland": "Iceland", "norway": "Norway", "hawaii": "Hawaii"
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

    try:
        prompt = f"Extract only the destination city or country from this query:\n{query}\nReturn only destination name."
        response = llm.invoke(prompt)
        res = response.content.strip().split("\n")[0].strip(". ")
        return res if res else "Destination"
    except Exception:
        return "Destination"


if __name__ == "__main__":
    asyncio.run(main())