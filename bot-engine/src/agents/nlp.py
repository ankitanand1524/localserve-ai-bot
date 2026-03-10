# bot-engine/src/agents/nlp.py
import json, re, logging
import anthropic
from src.config import get_settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an intent extraction engine for an Indian hyperlocal services app.
Users write in English, Hindi, Hinglish, or mixed. Respond ONLY with valid JSON — no markdown, no backticks.

{
  "service_type": "car_wash|saloon|plumber|electrician|home_cleaning|ac_repair|pest_control|laundry|other",
  "service_raw": "exact phrase user used",
  "location_text": "extracted location string or null",
  "filters": { "budget_max": null, "open_now": null, "min_rating": null },
  "is_followup": false,
  "followup_index": null,
  "is_booking_request": false,
  "is_greeting": false,
  "language": "english|hindi|hinglish",
  "confidence": 0.0
}"""

SERVICE_KEYWORDS = {
    "car_wash":      ["car wash","car clean","gadi dhona","car saaf","vehicle wash"],
    "saloon":        ["saloon","salon","barber","haircut","baal","nai","beauty parlour"],
    "plumber":       ["plumber","plumbing","pipe","nali","water leak"],
    "electrician":   ["electrician","electric","bijli","wiring","switchboard"],
    "home_cleaning": ["home cleaning","house cleaning","maid","safai","jhadu"],
    "ac_repair":     ["ac repair","ac service","air conditioner","aircon"],
    "pest_control":  ["pest control","cockroach","termite","keeda"],
    "laundry":       ["laundry","dry clean","kapde","washing","dhobi"],
}

async def extract_intent(text: str, session: dict = {}) -> dict:
    t = text.strip().lower()

    # Fast-path rules — no Claude call needed
    if re.match(r"^(hi|hello|hey|namaskar|namaste|jai hind)$", t):
        return {"is_greeting": True, "confidence": 1.0}
    if re.match(r"^[123]$", t):
        return {"is_followup": True, "followup_index": int(t) - 1, "confidence": 1.0}
    if re.search(r"\b(book|booking|book kar|reserve)\b", t):
        return {"is_booking_request": True, "confidence": 0.9}

    settings = get_settings()
    if not settings.anthropic_api_key.startswith("sk-ant"):
        return _keyword_fallback(t, session)

    try:
        client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
        ctx = ""
        if session.get("last_service"):  ctx += f"\nLast search: {session['last_service']}"
        if session.get("last_location"): ctx += f"\nLast location: {session['last_location']}"

        res = await client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=300,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": f'Message: "{text}"{ctx}\nExtract intent as JSON.'}],
        )
        return json.loads(res.content[0].text.strip())
    except Exception as e:
        logger.warning(f"NLP fallback: {e}")
        return _keyword_fallback(t, session)

def _keyword_fallback(text: str, session: dict) -> dict:
    for stype, kws in SERVICE_KEYWORDS.items():
        if any(kw in text for kw in kws):
            m = re.search(r"(?:near|in|at|around)\s+(.+?)(?:\s*$)", text)
            return {
                "service_type": stype, "service_raw": text,
                "location_text": m.group(1).strip() if m else session.get("last_location"),
                "filters": {}, "confidence": 0.5,
            }
    return {"service_type": "other", "service_raw": text, "confidence": 0.1}
