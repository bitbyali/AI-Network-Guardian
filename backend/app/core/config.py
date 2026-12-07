from functools import lru_cache
from pathlib import Path

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(REPO_ROOT / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "development"
    PROJECT_NAME: str = "AI Network Guardian"
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str
    REDIS_URL: str

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_EXPIRE_DAYS: int = 7

    COOKIE_SECURE: bool = False
    ACCESS_COOKIE_NAME: str = "ainguard_access"
    REFRESH_COOKIE_NAME: str = "ainguard_refresh"
    CSRF_COOKIE_NAME: str = "ainguard_csrf"
    CSRF_HEADER_NAME: str = "X-CSRF-Token"

    AGENT_KEY_PEPPER: str
    HMAC_MAX_SKEW_SECONDS: int = 60
    HMAC_NONCE_TTL_SECONDS: int = 120

    LOGIN_RATE_LIMIT_ATTEMPTS: int = 5
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 60
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    ADMIN_USERNAME: str = ""
    ADMIN_PASSWORD: str = ""
    INITIAL_ADMIN_USERNAME: str = "admin"
    INITIAL_ADMIN_EMAIL: str = "admin@ainguard.local"
    INITIAL_ADMIN_PASSWORD: str = "ChangeMe!Admin2026#Secure"

    REDIS_SSE_CHANNEL: str = "ainguard:events:live"

    # TimescaleDB metric retention: older than this are dropped automatically
    METRICS_RETENTION_DAYS: int = 10

    # Resource threshold percentages (0-100)
    RESOURCE_CPU_THRESHOLD_PCT: float = 90.0
    RESOURCE_RAM_THRESHOLD_PCT: float = 90.0
    RESOURCE_DISK_THRESHOLD_PCT: float = 90.0
    # Network throughput spike: multiplier over rolling 60-minute average
    RESOURCE_NET_SPIKE_MULTIPLIER: float = 1.5

    @field_validator("AGENT_KEY_PEPPER")
    @classmethod
    def validate_pepper_hex(cls, value: str) -> str:
        raw = bytes.fromhex(value)
        if len(raw) != 32:
            raise ValueError("AGENT_KEY_PEPPER must be a 64-character hex string (32 bytes)")
        return value

    @model_validator(mode="after")
    def sync_admin_credentials(self) -> "Settings":
        if self.ADMIN_USERNAME.strip():
            self.ADMIN_USERNAME = self.ADMIN_USERNAME.strip()
            self.INITIAL_ADMIN_USERNAME = self.ADMIN_USERNAME
        else:
            self.ADMIN_USERNAME = self.INITIAL_ADMIN_USERNAME

        if self.ADMIN_PASSWORD:
            self.INITIAL_ADMIN_PASSWORD = self.ADMIN_PASSWORD
        else:
            self.ADMIN_PASSWORD = self.INITIAL_ADMIN_PASSWORD
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
