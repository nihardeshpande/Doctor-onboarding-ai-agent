from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    debug: bool = True
    database_url: str = "sqlite:///./app.db"
    frontend_url: str = "http://localhost:3000"

    # Email configuration (Phase 2 — Email Outreach)
    email_provider: str = "smtp"
    email_from: str = "outreach@example.com"
    email_api_key: str | None = None

    # Backend URL for links in emails
    backend_url: str = "http://localhost:8000"

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None

    # Retell AI voice integration (Phase 4/5 — demo mode when any value is absent)
    retell_api_key: str | None = None
    retell_agent_id: str | None = None
    retell_from_number: str | None = None
    # When set, POST /webhooks/retell requires a matching X-Retell-Secret header.
    retell_webhook_secret: str | None = None


settings = Settings()
