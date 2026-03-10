# bot-engine/src/agents/orchestrator.py
import logging
from src.agents.nlp       import extract_intent
from src.agents.search    import search_nearby, get_place_details
from src.agents.formatter import format_results_list, format_provider_detail, format_welcome, format_error
from src.utils.session    import get_session, set_session

logger = logging.getLogger(__name__)

async def handle_message(phone: str, text: str | None, msg_type: str = "text", location: dict | None = None) -> str:
    session = await get_session(phone)

    # Location pin shared
    if msg_type == "location" and location:
        lat, lng = location["latitude"], location["longitude"]
        label = location.get("name") or location.get("address") or f"{lat:.4f},{lng:.4f}"
        await set_session(phone, {"user_coords": {"lat": lat, "lng": lng}, "last_location": label})
        if session.get("pending_service"):
            return await _search(phone, session["pending_service"], label, {"lat": lat, "lng": lng}, session)
        return f"📍 Got your location: *{label}*\n\nWhat service do you need?"

    intent = await extract_intent(text or "", session)

    if intent.get("is_greeting"):
        if session.get("last_service"):
            return f"👋 Welcome back!\n\nLast: *{session['last_service'].replace('_',' ')}* near *{session['last_location']}*.\n\nWhat do you need?"
        return format_welcome()

    if intent.get("is_followup"):
        results = session.get("last_results", [])
        idx = intent.get("followup_index", 0)
        if not results or idx >= len(results):
            return "Search for a service first! E.g. _\"Car wash near Connaught Place\"_"
        details = await get_place_details(results[idx]["place_id"])
        return format_provider_detail(results[idx], details)

    if intent.get("is_booking_request"):
        return format_error("booking_phase2")

    service = intent.get("service_type")
    if not service or service == "other":
        return format_error("service_not_supported")

    location_text = intent.get("location_text") or session.get("last_location")
    coords        = None if intent.get("location_text") else session.get("user_coords")

    if not location_text and not coords:
        await set_session(phone, {"pending_service": service})
        return format_error("no_location")

    return await _search(phone, service, location_text, coords, session, intent.get("filters", {}))

async def _search(phone, service, location_text, coords, session, filters={}):
    result = await search_nearby(service, location_text, coords, filters)
    err = result.get("error")
    if err == "location_not_found": return format_error("location_not_found", {"location": location_text})
    if err in ("api_error", "network_error"): return format_error("api_error")
    await set_session(phone, {
        "last_service": service, "last_location": location_text,
        "last_results": result["results"], "user_coords": result.get("coords"),
        "pending_service": None,
    })
    return format_results_list(result["results"], service, location_text or "your location")
