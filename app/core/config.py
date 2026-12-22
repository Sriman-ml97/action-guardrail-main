import logging
import os
import warnings
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("action-guardrails")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Action Guardrails API"
    app_version: str = "1.0.0"
    app_env: str = "development"
    log_level: str = "INFO"
    policies_path: str = "policies/policies.yaml"
    database_url: str | None = None
    database_echo: bool = False

    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-3-haiku-20240307"
    aws_region: str | None = None
    bedrock_model_id: str | None = "anthropic.claude-3-sonnet-20240229"
    groq_api_key: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"
    llm_log_prompts: bool = False

    cors_origins: str = "http://localhost:5173,http://localhost:3000,http://localhost"

    internal_email_domains: str = "company.com"

    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_pass: str = ""
    smtp_sender: str = "guardrail@actionguardrails.local"

    rate_limit_enabled: bool = True
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.jwt_secret == "change-me-in-production" and self.app_env == "production":
            warnings.warn(
                "Default JWT_SECRET is insecure. Set a strong JWT_SECRET environment variable.",
                RuntimeWarning,
            )


settings = Settings()
