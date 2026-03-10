# bot-engine/src/config.py
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    # WhatsApp (for sending replies — bot engine sends directly)
    whatsapp_token: str = ""
    whatsapp_phone_number_id: str = ""

    # AI
    anthropic_api_key: str = ""

    # Google
    google_places_api_key: str = ""

    # Redis (shared with gateway for session state)
    redis_url: str = ""

    # MongoDB
    mongodb_uri: str = ""

    # Server
    port: int = 8000
    environment: str = "development"

    @property
    def is_dev(self) -> bool:
        return self.environment == "development"

    class Config:
        env_file = ".env"
        case_sensitive = False

@lru_cache()
def get_settings() -> Settings:
    return Settings()
