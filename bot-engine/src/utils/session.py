# bot-engine/src/utils/session.py
import json
import logging
import redis.asyncio as aioredis
from src.config import get_settings

logger = logging.getLogger(__name__)
SESSION_TTL = 60 * 30  # 30 minutes
_client = None

def _redis():
    global _client
    if _client is None and get_settings().redis_url:
        _client = aioredis.from_url(
            get_settings().redis_url,
            decode_responses=True,
            socket_connect_timeout=3,
        )
    return _client

async def get_session(phone: str) -> dict:
    try:
        r = _redis()
        if not r: return {}
        raw = await r.get(f"session:{phone}")
        return json.loads(raw) if raw else {}
    except Exception as e:
        logger.warning(f"Session get failed: {e}")
        return {}

async def set_session(phone: str, data: dict) -> dict:
    try:
        r = _redis()
        if not r: return data
        existing = await get_session(phone)
        merged = {**existing, **data}
        await r.setex(f"session:{phone}", SESSION_TTL, json.dumps(merged))
        return merged
    except Exception as e:
        logger.warning(f"Session set failed: {e}")
        return data
