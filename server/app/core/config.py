from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Values that ship in .env.example. They are fine for local development, but a
# deployed API signing JWTs with a public placeholder lets anyone forge tokens.
PLACEHOLDER_SECRETS = {"super-secret-change-me", "change-me", "secret"}
RELAXED_ENVS = {"development", "test"}
MIN_SECRET_LENGTH = 32


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "AI Assignment Similarity Checker API"
    app_env: str = "development"
    secret_key: str
    access_token_expire_minutes: int = 1440
    database_url: str
    ml_service_url: str
    client_url: str = "http://localhost:3000"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    upload_dir: str = "uploads"
    report_dir: str = "reports"

    @model_validator(mode="after")
    def reject_weak_secret_outside_dev(self) -> "Settings":
        if self.app_env.lower() in RELAXED_ENVS:
            return self
        if self.secret_key in PLACEHOLDER_SECRETS or len(self.secret_key) < MIN_SECRET_LENGTH:
            raise ValueError(
                f"SECRET_KEY must be a unique value of at least {MIN_SECRET_LENGTH} characters "
                f"when APP_ENV={self.app_env!r}. Generate one with: "
                "python -c \"import secrets; print(secrets.token_urlsafe(48))\""
            )
        return self


settings = Settings()

