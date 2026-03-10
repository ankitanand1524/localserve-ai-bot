# bot-engine/src/agents/formatter.py
ICONS = {"car_wash":"🚗","saloon":"✂️","plumber":"🔧","electrician":"⚡","home_cleaning":"🧹","ac_repair":"❄️","pest_control":"🐛","laundry":"👕"}
PRICES = ["","₹ Budget","₹₹ Moderate","₹₹₹ Premium","₹₹₹₹ Luxury"]

def _stars(r): return ("⭐" * min(round(r), 5) + f" {r:.1f}") if r else "⭐ No ratings"
def _open(o):  return (" · 🟢 Open" if o else " · 🔴 Closed") if o is not None else ""
def _dist(d):  return f"{round(d*1000)}m away" if d < 1 else f"{d:.1f} km away"

def format_results_list(results: list, service_type: str, location: str) -> str:
    icon = ICONS.get(service_type, "🔍")
    label = service_type.replace("_", " ").title()
    if not results:
        return (f"😔 No *{label}* found near *{location}*.\n\n"
                "Try:\n• Add city name\n• Share 📍 location\n• Try a different service")
    lines = [f"{icon} Found *{len(results)} options* near {location}:\n"]
    for i, r in enumerate(results, 1):
        price = PRICES[r["price_level"]] if r.get("price_level") else ""
        rev   = f" ({r['user_ratings_total']:,} reviews)" if r.get("user_ratings_total") else ""
        lines += [f"*{i}. {r['name']}*",
                  f"📍 {_dist(r['dist_km'])}{_open(r.get('open_now'))}",
                  f"{_stars(r.get('rating'))}{rev}",
                  f"💰 {price}" if price else "", ""]
    lines.append("_Reply *1*, *2*, or *3* for details_")
    return "\n".join(l for l in lines if l is not None)

def format_provider_detail(p: dict, details: dict | None = None) -> str:
    lines = [f"📍 *{p['name']}*\n", f"📌 {p['address']}"]
    if p.get("rating"):
        rev = f" ({p.get('user_ratings_total',0):,} reviews)" if p.get("user_ratings_total") else ""
        lines.append(f"{_stars(p['rating'])}{rev}")
    if p.get("open_now") is not None:
        lines.append("🟢 Open now" if p["open_now"] else "🔴 Currently closed")
    if details:
        if details.get("formatted_phone_number"):
            lines.append(f"📞 {details['formatted_phone_number']}")
        for h in (details.get("opening_hours") or {}).get("weekday_text", [])[:3]:
            lines.append(f"  {h}")
    lines += [f"\n🗺️ https://www.google.com/maps/place/?q=place_id:{p['place_id']}",
              "\n_Reply *BOOK* to check availability_"]
    return "\n".join(lines)

def format_welcome() -> str:
    return ("👋 *Welcome to LocalServe!*\n\n"
            "Find local services anywhere in India — on WhatsApp.\n\n"
            '• _"Car wash near Connaught Place Delhi"_\n'
            '• _"Saloon in Bandra Mumbai under ₹200"_\n'
            '• _"Plumber near me Bengaluru"_\n\n'
            "What do you need today?")

def format_error(kind: str, ctx: dict = {}) -> str:
    return {
        "location_not_found":    f"📍 Can't find *\"{ctx.get('location','')}\"*.\n\nTry adding city name or sharing 📎 location.",
        "service_not_supported": "🤔 Not sure what service you need.\n\n🚗 Car wash · ✂️ Saloon · 🔧 Plumber\n⚡ Electrician · 🧹 Cleaning · ❄️ AC repair",
        "no_location":           "📍 Where should I search?\n\nType area name or share 📎 location.",
        "api_error":             "😕 Something went wrong. Please try again!",
        "booking_phase2":        "📅 *Booking coming soon!*\n\nCall provider directly from their details for now. 🚀",
    }.get(kind, "😕 Please try again!")
