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
    REDIS_ML_QUEUE: str = "ainguard:queue:ml_scoring"
    REDIS_ML_TRAIN_QUEUE: str = "ainguard:queue:ml_training"

    ML_ARTIFACTS_DIR: str = str(REPO_ROOT / "ml" / "artifacts")
    ML_COLDSTART_MIN_SAMPLES: int = 15
    ML_MIN_TRAIN_SAMPLES: int = 60
    ML_ROLLING_WINDOW_SIZE: int = 120
    ML_TRAIN_LOCK_TTL_SECONDS: int = 120
    ALERT_COOLDOWN_SECONDS: int = 600

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_TIMEOUT_SECONDS: float = 15.0
    ASSISTANT_RATE_LIMIT_REQUESTS: int = 10
    ASSISTANT_RATE_LIMIT_WINDOW_SECONDS: int = 60
    REPORT_EXPORT_MAX_ROWS: int = 5000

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
