# bot-engine/src/agents/search.py
import math, logging
import httpx
from src.config import get_settings

logger = logging.getLogger(__name__)

GEO_URL     = "https://maps.googleapis.com/maps/api/geocode/json"
PLACES_URL  = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
DETAILS_URL = "https://maps.googleapis.com/maps/api/place/details/json"

TYPE_MAP = {
    "car_wash":      {"type": "car_wash",          "keyword": "car wash cleaning"},
    "saloon":        {"type": "beauty_salon",       "keyword": "saloon barber haircut"},
    "plumber":       {"type": "plumber",            "keyword": "plumber plumbing"},
    "electrician":   {"type": "electrician",        "keyword": "electrician electrical"},
    "home_cleaning": {"type": "home_goods_store",   "keyword": "home cleaning maid service"},
    "ac_repair":     {"type": "electrician",        "keyword": "AC repair air conditioner"},
    "pest_control":  {"type": "general_contractor", "keyword": "pest control"},
    "laundry":       {"type": "laundry",            "keyword": "laundry dry clean dhobi"},
}

def _km(lat1, lng1, lat2, lng2):
    R = 6371
    dl, dg = math.radians(lat2-lat1), math.radians(lng2-lng1)
    a = math.sin(dl/2)**2 + math.cos(math.radians(lat1))*math.cos(math.radians(lat2))*math.sin(dg/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))

def _score(p, ulat, ulng):
    loc = p["geometry"]["location"]
    d   = _km(ulat, ulng, loc["lat"], loc["lng"])
    return (p.get("rating", 3.5)/5)*0.6 + max(0, 1-d/10)*0.4, round(d, 1)

async def geocode_location(text: str) -> dict | None:
    try:
        async with httpx.AsyncClient(timeout=6) as c:
            r = await c.get(GEO_URL, params={"address": text+", India", "key": get_settings().google_places_api_key, "region": "in"})
        d = r.json()
        if d.get("status") != "OK" or not d.get("results"): return None
        loc = d["results"][0]["geometry"]["location"]
        return {"lat": loc["lat"], "lng": loc["lng"], "formatted_address": d["results"][0]["formatted_address"]}
    except Exception as e:
        logger.error(f"Geocode error: {e}"); return None

async def search_nearby(service_type: str, location_text: str | None, user_coords: dict | None = None, filters: dict = {}) -> dict:
    coords = user_coords or (await geocode_location(location_text) if location_text else None)
    if not coords: return {"error": "location_not_found", "results": []}

    mapping = TYPE_MAP.get(service_type)
    if not mapping: return {"coords": coords, "error": "service_not_supported", "results": []}

    params = {
        "location": f"{coords['lat']},{coords['lng']}", "radius": 5000,
        "key": get_settings().google_places_api_key, "language": "en",
        "type": mapping["type"], "keyword": mapping["keyword"],
    }
    if filters.get("open_now"): params["opennow"] = "true"

    try:
        async with httpx.AsyncClient(timeout=9) as c:
            r = await c.get(PLACES_URL, params=params)
        d = r.json()
        if d.get("status") == "ZERO_RESULTS": return {"coords": coords, "results": []}
        if d.get("status") != "OK": return {"coords": coords, "error": "api_error", "results": []}

        places = []
        for p in d["results"]:
            sc, dist = _score(p, coords["lat"], coords["lng"])
            if filters.get("min_rating") and (p.get("rating") or 0) < filters["min_rating"]: continue
            places.append({
                "place_id": p["place_id"], "name": p["name"],
                "address": p.get("vicinity", ""), "rating": p.get("rating"),
                "user_ratings_total": p.get("user_ratings_total", 0),
                "open_now": p.get("opening_hours", {}).get("open_now"),
                "price_level": p.get("price_level"),
                "location": p["geometry"]["location"],
                "dist_km": dist, "score": sc,
            })
        places.sort(key=lambda x: x["score"], reverse=True)
        return {"coords": coords, "results": places[:3]}
    except Exception as e:
        logger.error(f"Places error: {e}"); return {"coords": coords, "error": "network_error", "results": []}

async def get_place_details(place_id: str) -> dict | None:
    try:
        async with httpx.AsyncClient(timeout=6) as c:
            r = await c.get(DETAILS_URL, params={
                "place_id": place_id,
                "fields": "name,formatted_address,formatted_phone_number,opening_hours,rating",
                "key": get_settings().google_places_api_key, "language": "en",
            })
        d = r.json()
        return d.get("result") if d.get("status") == "OK" else None
    except Exception as e:
        logger.error(f"Details error: {e}"); return None
