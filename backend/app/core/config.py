import secrets
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_INSECURE_DEFAULTS = {
    "",
    "cashflow-dev-jwt-secret-minimum-32-bytes",
    "change-me",
    "secret",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    database_url: str = "sqlite:///./cashflow.db"
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"
    jwt_secret: str = ""
    cors_origins: str = "http://localhost:3103,http://127.0.0.1:3103"
    seed_demo_on_start: bool = False

    @model_validator(mode="after")
    def validate_security_settings(self) -> "Settings":
        env = self.environment.strip().lower()
        secret = self.jwt_secret.strip()
        if env == "production":
            if secret in _INSECURE_DEFAULTS or len(secret) < 32:
                raise ValueError("Production requires JWT_SECRET >= 32 chars and not a default placeholder")
        elif not secret:
            self.jwt_secret = secrets.token_urlsafe(48)
        return self

    @property
    def sqlalchemy_url(self) -> str:
        url = self.database_url
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url


settings = Settings()
