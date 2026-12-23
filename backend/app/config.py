from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql://portal_ma:portal_ma_dev_trocar@127.0.0.1:5432/portal_ma"
    session_hours: int = 12
    cookie_secure: bool = False
    cors_origins: str = "http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:8000"
    automation_api_key: str = ""

    auth_google_enabled: bool = False
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = ""
    google_allowed_domains: str = "mataide.adv.br,mataidejuridico.adv.br"

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def google_domains_list(self) -> list[str]:
        return [d.strip().lower() for d in self.google_allowed_domains.split(",") if d.strip()]

    anthropic_api_key: str = ""
    claude_model_strategic: str = "claude-sonnet-5-6"
    claude_model_fast: str = "claude-haiku-5-5"
    claude_timeout_seconds: float = 90.0

    @property
    def claude_ativo(self) -> bool:
        return bool(self.anthropic_api_key.strip())


settings = Settings()