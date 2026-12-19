"""
geo.py — worldwide geocoding + distance/transport helpers + map rendering.

Geocoding is hybrid: a fast built-in table of major cities first, then the free
Open-Meteo geocoding API (no key) for ANY place on earth, with caching. Also
provides great-circle distance and a smart flight-vs-road transport suggestion.
"""

from __future__ import annotations
import math
import re
from typing import Optional, Tuple, Dict, List

try:
    import requests
except Exception:
    requests = None

# ── City / hub coordinates (lat, lon). Keys are lowercase. ──────────────────
CITY_COORDS: Dict[str, Tuple[float, float]] = {
    # India
    "mumbai": (19.0760, 72.8777), "delhi": (28.6139, 77.2090), "new delhi": (28.6139, 77.2090),
    "bengaluru": (12.9716, 77.5946), "bangalore": (12.9716, 77.5946), "pune": (18.5204, 73.8567),
    "hyderabad": (17.3850, 78.4867), "chennai": (13.0827, 80.2707), "kolkata": (22.5726, 88.3639),
    "ahmedabad": (23.0225, 72.5714), "jaipur": (26.9124, 75.7873), "goa": (15.2993, 74.1240),
    "kochi": (9.9312, 76.2673), "kerala": (10.8505, 76.2711), "manali": (32.2432, 77.1892),
    "srinagar": (34.0837, 74.7973), "kashmir": (34.0837, 74.7973), "lucknow": (26.8467, 80.9462),
    # East & Southeast Asia
    "tokyo": (35.6762, 139.6503), "japan": (35.6762, 139.6503), "osaka": (34.6937, 135.5023),
    "kyoto": (35.0116, 135.7681), "singapore": (1.3521, 103.8198), "bangkok": (13.7563, 100.5018),
    "thailand": (13.7563, 100.5018), "phuket": (7.8804, 98.3923), "bali": (-8.3405, 115.0920),
    "indonesia": (-6.2088, 106.8456), "jakarta": (-6.2088, 106.8456), "hanoi": (21.0278, 105.8342),
    "vietnam": (21.0278, 105.8342), "ho chi minh": (10.8231, 106.6297), "seoul": (37.5665, 126.9780),
    "beijing": (39.9042, 116.4074), "shanghai": (31.2304, 121.4737), "hong kong": (22.3193, 114.1694),
    "kuala lumpur": (3.1390, 101.6869), "malaysia": (3.1390, 101.6869), "manila": (14.5995, 120.9842),
    # Middle East
    "dubai": (25.2048, 55.2708), "uae": (25.2048, 55.2708), "abu dhabi": (24.4539, 54.3773),
    "doha": (25.2854, 51.5310), "qatar": (25.2854, 51.5310), "istanbul": (41.0082, 28.9784),
    "turkey": (41.0082, 28.9784), "cairo": (30.0444, 31.2357), "egypt": (30.0444, 31.2357),
    "tel aviv": (32.0853, 34.7818), "riyadh": (24.7136, 46.6753),
    # Europe
    "london": (51.5074, -0.1278), "uk": (51.5074, -0.1278), "paris": (48.8566, 2.3522),
    "france": (48.8566, 2.3522), "rome": (41.9028, 12.4964), "italy": (41.9028, 12.4964),
    "milan": (45.4642, 9.1900), "venice": (45.4408, 12.3155), "amsterdam": (52.3676, 4.9041),
    "netherlands": (52.3676, 4.9041), "berlin": (52.5200, 13.4050), "germany": (52.5200, 13.4050),
    "munich": (48.1351, 11.5820), "madrid": (40.4168, -3.7038), "spain": (40.4168, -3.7038),
    "barcelona": (41.3851, 2.1734), "lisbon": (38.7223, -9.1393), "portugal": (38.7223, -9.1393),
    "zurich": (47.3769, 8.5417), "switzerland": (46.8182, 8.2275), "swiss": (46.8182, 8.2275),
    "geneva": (46.2044, 6.1432), "vienna": (48.2082, 16.3738), "austria": (48.2082, 16.3738),
    "athens": (37.9838, 23.7275), "greece": (37.9838, 23.7275), "santorini": (36.3932, 25.4615),
    "moscow": (55.7558, 37.6173), "russia": (55.7558, 37.6173), "prague": (50.0755, 14.4378),
    "dublin": (53.3498, -6.2603), "ireland": (53.3498, -6.2603), "oslo": (59.9139, 10.7522),
    "norway": (59.9139, 10.7522), "reykjavik": (64.1466, -21.9426), "iceland": (64.1466, -21.9426),
    "stockholm": (59.3293, 18.0686), "copenhagen": (55.6761, 12.5683), "brussels": (50.8503, 4.3517),
    # Americas
    "new york": (40.7128, -74.0060), "nyc": (40.7128, -74.0060), "usa": (40.7128, -74.0060),
    "los angeles": (34.0522, -118.2437), "san francisco": (37.7749, -122.4194),
    "chicago": (41.8781, -87.6298), "miami": (25.7617, -80.1918), "boston": (42.3601, -71.0589),
    "las vegas": (36.1699, -115.1398), "seattle": (47.6062, -122.3321), "washington": (38.9072, -77.0369),
    "toronto": (43.6532, -79.3832), "vancouver": (49.2827, -123.1207), "canada": (45.4215, -75.6972),
    "mexico city": (19.4326, -99.1332), "mexico": (19.4326, -99.1332), "cancun": (21.1619, -86.8515),
    "rio de janeiro": (-22.9068, -43.1729), "sao paulo": (-23.5505, -46.6333), "brazil": (-15.7975, -47.8919),
    "buenos aires": (-34.6037, -58.3816), "argentina": (-34.6037, -58.3816), "lima": (-12.0464, -77.0428),
    # Oceania & Africa
    "sydney": (-33.8688, 151.2093), "melbourne": (-37.8136, 144.9631), "australia": (-33.8688, 151.2093),
    "auckland": (-36.8485, 174.7633), "new zealand": (-36.8485, 174.7633),
    "cape town": (-33.9249, 18.4241), "johannesburg": (-26.2041, 28.0473), "south africa": (-30.5595, 22.9375),
    "nairobi": (-1.2921, 36.8219), "kenya": (-1.2921, 36.8219), "marrakech": (31.6295, -7.9811),
    "morocco": (31.7917, -7.0926), "maldives": (3.2028, 73.2207), "male": (4.1755, 73.5093),
    "mauritius": (-20.3484, 57.5522), "seychelles": (-4.6796, 55.4920),
}

# Common aliases → canonical key
_ALIASES = {
    "new delhi": "delhi", "bombay": "mumbai", "calcutta": "kolkata",
    "st petersburg": "moscow", "swiss alps": "switzerland", "the maldives": "maldives",
}


def _norm(name: str) -> str:
    n = (name or "").strip().lower()
    n = re.split(r"[,/|]", n)[0].strip()          # "Tokyo, Japan" -> "tokyo"
    n = re.sub(r"\s+", " ", n)
    return _ALIASES.get(n, n)


_ONLINE_CACHE: Dict[str, Optional[Tuple[float, float]]] = {}


def _online_geocode(name: str) -> Optional[Tuple[float, float]]:
    """Look up any place worldwide via the free Open-Meteo geocoding API (no key)."""
    if not requests or not name:
        return None
    key = name.strip().lower()
    if key in _ONLINE_CACHE:
        return _ONLINE_CACHE[key]
    coord = None
    try:
        r = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                         params={"name": name.split(",")[0].strip(), "count": 1,
                                 "language": "en", "format": "json"},
                         timeout=6)
        results = (r.json() or {}).get("results") or []
        if results:
            coord = (float(results[0]["latitude"]), float(results[0]["longitude"]))
    except Exception:
        coord = None
    _ONLINE_CACHE[key] = coord
    return coord


def geocode(name: str) -> Optional[Tuple[float, float]]:
    """Return (lat, lon) for ANY place: built-in table first, then online lookup."""
    if not name:
        return None
    key = _norm(name)
    if key in CITY_COORDS:
        return CITY_COORDS[key]
    # token fallback: scan words + adjacent bigrams ("hong kong", "new york")
    words = re.findall(r"[a-z]+", name.lower())
    for i in range(len(words)):
        if i + 1 < len(words):
            bg = _ALIASES.get(f"{words[i]} {words[i+1]}", f"{words[i]} {words[i+1]}")
            if bg in CITY_COORDS:
                return CITY_COORDS[bg]
        w = _ALIASES.get(words[i], words[i])
        if w in CITY_COORDS:
            return CITY_COORDS[w]
    # worldwide fallback — covers towns/cities not in the built-in table
    return _online_geocode(name)


def haversine_km(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    """Great-circle distance in kilometres between two (lat, lon) points."""
    R = 6371.0
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    dla, dlo = la2 - la1, lo2 - lo1
    h = math.sin(dla / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dlo / 2) ** 2
    return R * 2 * math.asin(math.sqrt(h))


def suggest_transport(km: float) -> Tuple[str, str]:
    """Return (short_label, planner_hint) recommending the sensible travel mode."""
    k = int(round(km))
    if km < 150:
        return (f"🚗 {k} km · road/local", f"Origin and destination are only ~{k} km apart — recommend road, taxi or local transport, NOT flights.")
    if km < 500:
        return (f"🚆 {k} km · train or road", f"~{k} km apart — a train or road trip is usually better than flying; treat flights as optional.")
    if km < 1500:
        return (f"✈️ {k} km · short flight or train", f"~{k} km apart — a short domestic flight or an overnight train both work well.")
    return (f"✈️ {k} km · flight", f"~{k} km apart — air travel is the practical option; include realistic flight routing.")


def known_cities() -> List[str]:
    """Title-cased list of suggestable cities (deduped by coordinate)."""
    seen, out = set(), []
    for k, v in CITY_COORDS.items():
        if v in seen:
            continue
        seen.add(v)
        out.append(k.title())
    return sorted(out)


def _great_circle(lat1, lon1, lat2, lon2, n=96):
    """Interpolate points along the great-circle path (for a curved arc)."""
    φ1, λ1, φ2, λ2 = map(math.radians, (lat1, lon1, lat2, lon2))
    d = 2 * math.asin(math.sqrt(math.sin((φ2 - φ1) / 2) ** 2 +
                                math.cos(φ1) * math.cos(φ2) * math.sin((λ2 - λ1) / 2) ** 2))
    if d == 0:
        return [lat1], [lon1]
    lats, lons = [], []
    for i in range(n + 1):
        f = i / n
        a = math.sin((1 - f) * d) / math.sin(d)
        b = math.sin(f * d) / math.sin(d)
        x = a * math.cos(φ1) * math.cos(λ1) + b * math.cos(φ2) * math.cos(λ2)
        y = a * math.cos(φ1) * math.sin(λ1) + b * math.cos(φ2) * math.sin(λ2)
        z = a * math.sin(φ1) + b * math.sin(φ2)
        lats.append(math.degrees(math.atan2(z, math.sqrt(x * x + y * y))))
        lons.append(math.degrees(math.atan2(y, x)))
    return lats, lons


def build_route_map(origin: str, destination: str):
    """
    Return (figure, info). figure is a Plotly go.Figure with a dark globe and a
    glowing great-circle route. info describes what was resolvable.
    """
    import plotly.graph_objects as go

    o = geocode(origin) if origin else None
    d = geocode(destination) if destination else None

    fig = go.Figure()
    fig.update_geos(
        projection_type="natural earth",
        showland=True, landcolor="#1b2436",
        showocean=True, oceancolor="#0b1120",
        showcountries=True, countrycolor="#2b3752",
        showcoastlines=True, coastlinecolor="#2b3752",
        bgcolor="rgba(0,0,0,0)", showframe=False,
        lataxis=dict(showgrid=True, gridcolor="rgba(120,140,180,0.08)"),
        lonaxis=dict(showgrid=True, gridcolor="rgba(120,140,180,0.08)"),
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=0, r=0, t=0, b=0), height=420, showlegend=False,
        font=dict(color="#cbd5e1"),
    )

    points = []
    if o and d:
        lats, lons = _great_circle(o[0], o[1], d[0], d[1])
        # soft glow underlay + bright route
        fig.add_trace(go.Scattergeo(lat=lats, lon=lons, mode="lines",
                                    line=dict(width=7, color="rgba(56,189,248,0.25)"),
                                    hoverinfo="skip"))
        fig.add_trace(go.Scattergeo(lat=lats, lon=lons, mode="lines",
                                    line=dict(width=2.5, color="#38bdf8"), hoverinfo="skip"))
        points = [(origin, o, "#34d399", "● Origin"), (destination, d, "#f472b6", "★ Destination")]
        # fit view
        fig.update_geos(lataxis_range=[min(o[0], d[0]) - 18, max(o[0], d[0]) + 18],
                        lonaxis_range=[min(o[1], d[1]) - 18, max(o[1], d[1]) + 18])
    elif d:
        points = [(destination, d, "#f472b6", "★ Destination")]
        fig.update_geos(center=dict(lat=d[0], lon=d[1]), projection_scale=1.6)
    elif o:
        points = [(origin, o, "#34d399", "● Origin")]
        fig.update_geos(center=dict(lat=o[0], lon=o[1]), projection_scale=1.6)

    for label, (lat, lon), color, tag in points:
        fig.add_trace(go.Scattergeo(
            lat=[lat], lon=[lon], mode="markers+text",
            text=[f"  {label.split(',')[0].title()}"], textposition="top right",
            textfont=dict(size=13, color="#e2e8f0"),
            marker=dict(size=13, color=color, line=dict(width=2, color="white"),
                        opacity=0.95),
            hovertext=f"{tag}: {label.title()}", hoverinfo="text"))

    info = {
        "origin_ok": o is not None, "destination_ok": d is not None,
        "has_route": bool(o and d),
        "origin": origin, "destination": destination,
    }
    return fig, info