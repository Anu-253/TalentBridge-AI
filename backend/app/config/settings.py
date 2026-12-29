"""Environment-based configuration. Nothing secret is hardcoded here."""
from functools import lru_cache

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", populate_by_name=True, hide_input_in_errors=True, env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "TalentBridge AI API"
    app_version: str = "1.0.0"
    environment: str = "development"

    # MongoDB Atlas (required to serve; never hardcode)
    mongodb_uri: str = Field(default="", validation_alias=AliasChoices("MONGODB_URI", "MONGO_URI"), repr=False)
    mongodb_db: str = Field(default="", validation_alias=AliasChoices("MONGODB_DB", "DATABASE_NAME"))

    # JWT (secret required, >= 32 chars)
    jwt_secret: str = Field(default="", repr=False)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    # CORS: comma-separated list of allowed frontend origins
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Resume uploads
    upload_dir: str = "uploads"
    max_upload_mb: int = 5

    # AI/ML integration: "ml" (local), "mock" (deterministic placeholder) or "http"
    ai_provider: str = "ml"
    groq_api_key: str = Field(default="", repr=False)
    groq_model: str = "openai/gpt-oss-120b"
    groq_enabled: bool = False
    agent_planner: bool = False
    pip_local: bool = False
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = Field(default="",repr=False)
    smtp_from: str = ""
    ai_service_url: str = ""
    ai_service_timeout_seconds: float = 30.0

    # PROVISIONAL match scoring (from the recruiter portal), pending agreement
    # with Member 4. Must sum to 100.
    score_weight_required: float = 70.0
    score_weight_preferred: float = 15.0
    score_weight_experience: float = 15.0
    # Candidate-facing match level thresholds (from JobMatching.jsx)
    level_strong_min: int = 80
    level_moderate_min: int = 60
    # Recruiter-facing readiness thresholds (from the recruiter portal)
    readiness_ready_min: int = 85
    readiness_nearly_min: int = 65
    # Profile-wide readiness = mean of the top N job match scores
    readiness_top_n: int = 5

    @model_validator(mode="after")
    def _weights_sum_to_100(self):
        total = (
            self.score_weight_required
            + self.score_weight_preferred
            + self.score_weight_experience
        )
        if abs(total - 100.0) > 1e-6:
            raise ValueError("SCORE_WEIGHT_* values must sum to 100")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
