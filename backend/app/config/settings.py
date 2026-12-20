from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Strategix AI"
    APP_VERSION: str = "0.1.0"

    HOST: str = "127.0.0.1"
    PORT: int = 8000

    DATABASE_URL: str

    SECRET_KEY: str

    ALGORITHM: str = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # The browser session lives in an HttpOnly cookie that page scripts
    # cannot read. Secure (HTTPS-only) must be on in any deployment; it is
    # off by default only so local http://localhost development works.
    SESSION_COOKIE_NAME: str = "strategix_session"
    COOKIE_SECURE: bool = False

    DEBUG: bool = True

    ENVIRONMENT: str = "development"

    # SQLAlchemy statement echo. Kept separate from DEBUG so debug mode
    # doesn't flood the logs with every SQL statement and its params.
    DB_ECHO: bool = False

    # Comma-separated browser origins allowed to call the API directly.
    # The Vite dev server proxies /api, so this only matters when the
    # frontend is configured to hit the backend URL itself.
    CORS_ORIGINS: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:5174,http://127.0.0.1:5174,"
        "http://localhost:4173,http://127.0.0.1:4173"
    )

    # Upper bound on natural-language questions sent to the AI endpoints.
    AI_MAX_QUESTION_LENGTH: int = 1000

    # Abuse limits. Failed logins are counted per IP address and email
    # (so a stranger cannot lock out the shared demo login) and per IP
    # address across all emails. AI questions are counted per user: each
    # one can be a paid Claude request.
    LOGIN_MAX_FAILED_ATTEMPTS: int = 5
    LOGIN_MAX_FAILED_PER_IP: int = 30
    LOGIN_LOCKOUT_WINDOW_SECONDS: int = 900
    AI_QUESTIONS_PER_MINUTE: int = 10
    AI_QUESTIONS_PER_DAY: int = 200

    # Claude writes answers and recommendations when a key is set; without
    # one the app uses its deterministic fallbacks (templates, quotes).
    ANTHROPIC_API_KEY: str | None = None
    LLM_MODEL: str = "claude-opus-5-5"
    # low | medium | high | xhigh | max: trades depth for cost and speed.
    LLM_EFFORT: str = "medium"
    LLM_MAX_TOKENS: int = 4000
    LLM_TIMEOUT_SECONDS: float = 60.0

    # Knowledge assistant semantic search: a small local embedding model
    # (downloaded once, no API key). Falls back to keyword search when
    # disabled or when the model cannot be loaded.
    SEMANTIC_SEARCH_ENABLED: bool = True
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"
    # Where the model files are cached; None uses fastembed's default.
    EMBEDDING_CACHE_DIR: str | None = None

    # Built dashboard (frontend/dist) to serve from the API's own address,
    # as in the Docker image. Unset in local development (Vite serves it).
    FRONTEND_DIST: str | None = None

    # Demo deployment: load the bundled demo dataset into an empty database
    # and create a read-only demo login. See backend/app/etl/prepare_demo.py.
    DEMO_SEED: bool = False
    DEMO_USER_EMAIL: str | None = None
    DEMO_USER_PASSWORD: str | None = None

    @field_validator("DATABASE_URL")
    @classmethod
    def use_psycopg_driver(cls, value: str) -> str:
        """Hosting providers hand out postgres:// or postgresql:// URLs;
        SQLAlchemy needs the psycopg (v3) driver named explicitly."""
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix):]
        return value

    @property
    def cors_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()