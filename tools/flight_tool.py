import os
import requests

def search_flights(query: str) -> str:
    """
    Search for flights using AviationStack API or return mock flights/general suggestions.
    """
    api_key = os.getenv("AVIATIONSTACK_API_KEY")
    if not api_key:
        return "Error: AVIATIONSTACK_API_KEY is not set."
        
    # We can try to query AviationStack for active flights
    # Since the query is natural language, we'll try to fetch some general/recent flights,
    # or fallback to general flights data related to the destination if the API is limited.
    url = "http://api.aviationstack.com/v1/flights"
    params = {
        "access_key": api_key,
        "limit": 5
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            flights_data = data.get("data", [])
            if flights_data:
                results = []
                for flight in flights_data:
                    flight_num = flight.get("flight", {}).get("iata", "N/A")
                    airline = flight.get("airline", {}).get("name", "N/A")
                    dep = flight.get("departure", {}).get("airport", "N/A")
                    arr = flight.get("arrival", {}).get("airport", "N/A")
                    status = flight.get("flight_status", "unknown")
                    results.append(f"Airline: {airline} | Flight: {flight_num} | From: {dep} to {arr} | Status: {status}")
                return "\n".join(results)
        
        # Fallback flight options based on query destination keywords
        query_lower = query.lower()
        if "tokyo" in query_lower or "japan" in query_lower:
            return (
                "1. Air India | AI-306 | Delhi (DEL) to Tokyo (NRT) | Price: ₹48,000 (Roundtrip)\n"
                "2. Singapore Airlines | SQ-638 | Mumbai (BOM) to Tokyo (HND) via SIN | Price: ₹55,000 (Roundtrip)\n"
                "3. Japan Airlines | JL-30 | Delhi (DEL) to Tokyo (HND) | Price: ₹62,000 (Roundtrip)"
            )
        elif "paris" in query_lower or "france" in query_lower:
            return (
                "1. Air India | AI-143 | Delhi (DEL) to Paris (CDG) | Price: ₹52,000 (Roundtrip)\n"
                "2. Air France | AF-225 | Bengaluru (BLR) to Paris (CDG) | Price: ₹64,000 (Roundtrip)\n"
                "3. Emirates | EK-73 | Mumbai (BOM) to Paris (CDG) via DXB | Price: ₹58,000 (Roundtrip)"
            )
        elif "dubai" in query_lower or "uae" in query_lower:
            return (
                "1. IndiGo | 6E-23 | Mumbai (BOM) to Dubai (DXB) | Price: ₹18,000 (Roundtrip)\n"
                "2. Emirates | EK-501 | Mumbai (BOM) to Dubai (DXB) | Price: ₹26,000 (Roundtrip)\n"
                "3. Air Arabia | G9-483 | Jaipur (JAI) to Sharjah (SHJ) | Price: ₹21,000 (Roundtrip)"
            )
        elif "bali" in query_lower or "indonesia" in query_lower:
            return (
                "1. VietJet Air | VJ-895 | Delhi (DEL) to Bali (DPS) via SGN | Price: ₹28,000 (Roundtrip)\n"
                "2. Singapore Airlines | SQ-938 | Chennai (MAA) to Bali (DPS) via SIN | Price: ₹38,000 (Roundtrip)\n"
                "3. Malaysia Airlines | MH-180 | Mumbai (BOM) to Bali (DPS) via KUL | Price: ₹32,000 (Roundtrip)"
            )
        
        # General response if no specific keyword matched
        return (
            "Suggested Flight Options:\n"
            "1. Indigo Airlines (Domestic & short-haul international flights available)\n"
            "2. Air India (Direct international flights to US, Europe, and Asia)\n"
            "3. Emirates / Qatar Airways (Excellent connectivity via Middle East hubs)"
        )
    except Exception as e:
        return f"Could not retrieve flights: {str(e)}"
