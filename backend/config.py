from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Ghost Operator AI"
    debug: bool = False
    database_url: str = f"sqlite:///{BASE_DIR / 'data' / 'outreach.db'}"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    openrouter_api_key: str | None = None
    wire_api_key: str | None = None

    gmail_credentials_path: str = str(BASE_DIR / "credentials.json")
    gmail_token_path: str = str(BASE_DIR / "token.json")
    gmail_leads_label: str = "Leads"
    gmail_redirect_uri: str = "http://localhost:8000/api/gmail/callback"
    google_client_id: str | None = None
    google_client_secret: str | None = None
    business_context: str = "Smartphones"

    # Wire outbound pipeline
    wire_auto_send: bool = True
    wire_min_score: int = 50
    wire_max_leads_per_run: int = 30
    wire_send_delay_seconds: float = 2.0

    # Insert demo leads (Aayush Sharma, Divya S.) on startup for testing
    seed_test_leads: bool = True

    @property
    def gmail_oauth_configured(self) -> bool:
        if Path(self.gmail_credentials_path).exists():
            return True
        return bool(self.google_client_id and self.google_client_secret)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
