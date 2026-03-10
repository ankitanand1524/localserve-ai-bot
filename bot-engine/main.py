# bot-engine/main.py
# FastAPI bot engine — receives from Node.js gateway, sends to WhatsApp

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from src.config import get_settings
from src.agents.orchestrator import handle_message
from src.utils.whatsapp import send_text, mark_read

logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🐍 Bot Engine (Python/FastAPI) starting")
    logger.info(f"   Anthropic : {'✅' if settings.anthropic_api_key.startswith('sk-ant') else '⚠️  not set'}")
    logger.info(f"   Google    : {'✅' if settings.google_places_api_key else '⚠️  not set'}")
    logger.info(f"   Redis     : {'✅' if settings.redis_url else '⚠️  not set'}")
    yield


app = FastAPI(title="LocalServe Bot Engine", lifespan=lifespan)


# ── Health ────────────────────────────────────────────────
@app.get("/")
async def health():
    return {"status": "ok", "service": "LocalServe Bot Engine", "role": "python-intelligence"}


# ── Message schema from Node.js gateway ──────────────────
class IncomingMessage(BaseModel):
    phone:        str
    message_id:   str
    type:         str          # text | location | audio | image
    text:         str | None = None
    location:     dict | None = None
    contact_name: str | None = None


# ── Main process endpoint — called by Node.js gateway ─────
@app.post("/process")
async def process_message(msg: IncomingMessage):
    logger.info(f"📨 {msg.phone} ({msg.contact_name}) [{msg.type}]: {str(msg.text)[:60]}")

    # Mark as read (blue ticks)
    await mark_read(msg.message_id)

    try:
        if msg.type == "text" and msg.text:
            reply = await handle_message(msg.phone, msg.text, "text")

        elif msg.type == "location" and msg.location:
            reply = await handle_message(msg.phone, None, "location", msg.location)

        elif msg.type in ("audio", "voice"):
            reply = "🎤 Voice messages aren't supported yet!\n\nPlease type: _\"Car wash near Bandra\"_"

        elif msg.type in ("image", "document", "video"):
            reply = "📎 I can only read text for now.\n\nType: _\"Saloon near me in Pune\"_"

        else:
            return {"status": "ignored", "reason": f"type={msg.type}"}

        await send_text(msg.phone, reply)
        logger.info(f"📤 Replied to {msg.phone}")
        return {"status": "ok"}

    except Exception as e:
        logger.error(f"Error processing {msg.phone}: {e}", exc_info=True)
        await send_text(msg.phone, "😕 Something went wrong. Please try again!")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=settings.port, reload=settings.is_dev)
