import logging

from pydantic_settings import BaseSettings, SettingsConfigDict

log = logging.getLogger("finbuddy.config")


class Settings(BaseSettings):
    """All configuration is read from environment variables (or a local .env in
    development). Nothing is hardcoded: production supplies everything via the
    host's secret manager (Render / Vercel environment variables)."""

    # "development" | "production". Controls fail-fast guards and logging.
    environment: str = "development"

    # --- Database (required in production) -------------------------------------
    # Local dev falls back to SQLite so the app runs with zero infra. Production
    # MUST set DATABASE_URL to a managed Postgres URL, e.g.
    #   postgresql+psycopg2://user:pass@host:5432/dbname
    database_url: str = "sqlite:///./finbuddy.db"

    # --- Auth (required in production) -----------------------------------------
    jwt_secret: str = "dev-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24

    # --- CORS ------------------------------------------------------------------
    # Comma-separated list of allowed frontend origins, e.g.
    #   https://finbuddy.vercel.app,https://www.finbuddy.app
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # --- Optional infra (app degrades gracefully when absent) ------------------
    gemini_api_key: str = ""
    # -latest alias tracks Google's newest flash model so the pin never goes stale
    gemini_model: str = "gemini-flash-latest"
    neo4j_uri: str = ""
    neo4j_user: str = "neo4j"
    neo4j_password: str = ""
    redis_url: str = ""

    # --- NLU / failure handling ------------------------------------------------
    # auto = DistilBERT if models/distilbert-finbuddy exists and torch is installed, else TF-IDF.
    intent_backend: str = "auto"

    # --- Seed accounts (override in production!) --------------------------------
    seed_admin_username: str = "admin"
    seed_admin_email: str = "admin@finbuddy.local"
    seed_admin_password: str = "admin123"
    seed_mentor_username: str = "mentor_rahul"
    seed_mentor_email: str = "mentor.rahul@graminshakti.org"
    seed_mentor_password: str = "mentor123"

    # --- Rate limiting ---------------------------------------------------------
    auth_rate_limit: int = 20        # requests per window, per client IP, on login/signup
    api_rate_limit: int = 120        # per window, per client IP, on the ML endpoints (chat, nlu)
    auth_rate_window_sec: int = 60   # window length for both limits

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def uses_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    def assert_production_ready(self) -> None:
        """Fail fast on obviously-insecure production configuration."""
        problems = []
        if self.uses_sqlite:
            problems.append("DATABASE_URL is still SQLite: set a managed Postgres URL.")
        if self.jwt_secret == "dev-secret-change-in-production":
            problems.append("JWT_SECRET is the default dev value: set a strong random secret.")
        if not self.cors_origin_list or any("localhost" in o for o in self.cors_origin_list):
            problems.append("CORS_ORIGINS still contains localhost: set your deployed frontend origin.")
        if problems:
            raise RuntimeError("Refusing to start in production:\n  - " + "\n  - ".join(problems))
        if self.seed_admin_password == "admin123":
            log.warning("SEED_ADMIN_PASSWORD is the default demo value: rotate it for a real deployment.")


settings = Settings()
