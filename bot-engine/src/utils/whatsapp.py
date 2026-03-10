# bot-engine/src/utils/whatsapp.py
import logging
import httpx
from src.config import get_settings

logger = logging.getLogger(__name__)

def _url():
    pid = get_settings().whatsapp_phone_number_id
    return f"https://graph.facebook.com/v19.0/{pid}/messages"

def _headers():
    return {
        "Authorization": f"Bearer {get_settings().whatsapp_token}",
        "Content-Type": "application/json",
    }

async def send_text(to: str, text: str) -> None:
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text},
    }
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post(_url(), json=payload, headers=_headers())
            r.raise_for_status()
            logger.debug(f"Sent to {to}: {text[:50]}...")
    except Exception as e:
        logger.error(f"WA send failed to {to}: {e}")

async def mark_read(message_id: str) -> None:
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            await client.post(_url(), headers=_headers(), json={
                "messaging_product": "whatsapp",
                "status": "read",
                "message_id": message_id,
            })
    except Exception:
        pass
