"""Production-aware application settings.

All secrets come from the environment (or a local .env in development). The
browser never sees an API key or signing key.
"""

from __future__ import annotations

import logging
import secrets
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, ValidationInfo, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("hvacision.config")
BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB = f"sqlite:///{BASE_DIR / 'hvacision.db'}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Core
    environment: Literal["development", "staging", "production"] = "development"
    app_name: str = "HVACision AI"
    version: str = "1.2.0"
    database_url: str = Field(default=DEFAULT_DB)
    secret_key: str | None = None
    # Internal runtime flag: False when production is missing a fixed SECRET_KEY.
    auth_secret_configured: bool = True

    # Network / security
    # These are overridden by Vercel bindings in production; locals use defaults.
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    trusted_hosts: str = "localhost,127.0.0.1,testserver"
    rate_limit_per_minute: int = 60
    # Vercel will inject service URLs via bindings; read them here for convenience.
    # These are set per-service: WEB_APP_URL for the app service, AI_API_URL for the api service.
    service_url: str | None = None  # e.g. base URL of the calling service
    app_base_url: str | None = None  # base URL of the web app service
    api_base_url: str | None = None  # base URL of the ai/api service
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    password_min_length: int = 10
    auth_pbkdf2_iterations: int = 200_000
    allow_guest: bool = False
    allow_signup: bool = True
    # None means Strict locally and None (cross-site) in production, so
    # httpOnly refresh cookies work across Vercel frontend/backend domains.
    cookie_samesite: Literal["strict", "lax", "none"] | None = None
    docs_enabled: bool = True
    https_only: bool = False

    # Background work / observability
    redis_url: str | None = None
    ai_job_mode: Literal["redis", "sync"] = "sync"
    request_log_json: bool = True

    # AI (server-side only)
    ai_enabled: bool = True
    google_api_key: str | None = Field(
        default=None,
        # Both names are accepted; GOOGLE_API_KEY remains canonical.
        validation_alias=AliasChoices("GOOGLE_API_KEY", "GEMINI_API_KEY"),
    )
    gemini_model: str = "gemini-3.5-flash-lite"
    ai_timeout_seconds: float = 12.0
    ai_max_attempts: int = 3

    # Engineering governance
    require_engineering_approval: bool = False
    engineering_reviewer: str | None = None
    engineering_approval_date: str | None = None
    reference_source_version: str | None = None

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str | None) -> str:
        """Accept an empty value (local SQLite) or a raw Neon/Postgres URL.

        Neon's copyable connection string uses ``postgresql://``; SQLAlchemy 2
        works with it, but we pin the psycopg2 driver explicitly so the app and
        Alembic always agree. Neon also requires TLS, so add sslmode when a
        Neon host is pasted without it.
        """
        url = str(value or "").strip()
        if not url:
            return DEFAULT_DB
        if url.startswith("postgres://"):
            url = "postgresql+psycopg2://" + url[len("postgres://") :]
        elif url.startswith("postgresql://"):
            url = "postgresql+psycopg2://" + url[len("postgresql://") :]
        if "neon.tech" in url and "sslmode=" not in url:
            url = f"{url}{'&' if '?' in url else '?'}sslmode=require"
        return url

    @field_validator("allow_signup", "ai_enabled", "allow_guest", mode="before")
    @classmethod
    def normalize_placeholder_boolean(cls, value: object, info: ValidationInfo) -> object:
        """Ignore dashboard placeholders such as ``true|false``.

        Copy/pasted environment tables often leave boolean values as the
        literal placeholder ``true|false``. Pydantic rejects that at import and
        takes the whole serverless function down, so fall back to the field's
        safe default and log the misconfiguration.
        """
        if isinstance(value, str) and value.strip().lower() in {
            "",
            "true|false",
            "false|true",
            "true/false",
            "false/true",
            "t|f",
            "placeholder",
        }:
            default = False if info.field_name == "allow_guest" else True
            logger.warning(
                "Ignoring placeholder value for %s; using default %s",
                info.field_name,
                default,
            )
            return default
        return value

    @field_validator("trusted_hosts", mode="before")
    @classmethod
    def normalize_trusted_hosts(cls, value: str | None) -> str:
        """Accept hostnames with or without a scheme.

        Deployment dashboards often paste the full URL (for example
        ``https://api.example.com``), but Starlette's TrustedHostMiddleware
        expects bare hostnames. Normalising here prevents every request from
        being rejected with "Invalid host header".
        """
        hosts: list[str] = []
        for item in str(value or "").split(","):
            host = item.strip().rstrip("/")
            host = host.removeprefix("https://").removeprefix("http://")
            if host and host not in hosts:
                hosts.append(host)
        return ",".join(hosts)

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [item.strip() for item in self.cors_origins.split(",") if item.strip()]
        # Keep a harmless local default in non-production only.
        return origins

    @property
    def trusted_host_list(self) -> list[str]:
        return [item.strip() for item in self.trusted_hosts.split(",") if item.strip()]

    @property
    def cookie_samesite_value(self) -> Literal["strict", "lax", "none"]:
        if self.cookie_samesite:
            return self.cookie_samesite
        return "none" if self.is_production else "strict"

    @property
    def ai_available(self) -> bool:
        return self.ai_enabled and bool(self.google_api_key)

    @property
    def effective_cors_origins(self) -> list[str]:
        """Base origins plus any Vercel-injected service URLs."""
        base = self.cors_origin_list
        if self.service_url and self.service_url not in base:
            base.append(self.service_url)
        return base

    @property
    def effective_trusted_hosts(self) -> list[str]:
        base = self.trusted_host_list
        if self.service_url:
            host = (
                self.service_url.removeprefix("https://")
                .removeprefix("http://")
                .split("/")[0]
            )
            if host and host not in base:
                base.append(host)
        return base

    @property
    def engineering_approved(self) -> bool:
        return bool(
            self.engineering_reviewer
            and self.engineering_approval_date
            and self.reference_source_version
        )

    @model_validator(mode="after")
    def production_requirements(self) -> "Settings":
        if self.is_production:
            # A missing secret must not take down the whole function at import.
            # Fall back to an ephemeral key and warn loudly: public/read-only
            # endpoints stay up, but sessions will not survive a cold start
            # until SECRET_KEY is configured in the deployment environment.
            if not self.secret_key or len(self.secret_key) < 32:
                self.secret_key = secrets.token_urlsafe(48)
                self.auth_secret_configured = False
                logger.error(
                    "SECRET_KEY is missing or too short in production; "
                    "using an ephemeral key. Set SECRET_KEY (32+ chars) in the "
                    "deployment environment for working authentication."
                )
            secure_origins = [o for o in self.cors_origin_list if o.startswith("https://")]
            if len(secure_origins) != len(self.cors_origin_list):
                self.cors_origins = ",".join(secure_origins)
                logger.error(
                    "CORS_ORIGINS contained non-https origins in production; "
                    "they were ignored. Set exact https frontend origins."
                )
            self.docs_enabled = False
            self.https_only = True
            self.ai_job_mode = "redis" if self.redis_url else "sync"
        # Serverless/Vercel cannot run a durable Redis worker. Force sync unless
        # explicitly running in a non-Vercel environment with Redis.
        import os

        if os.getenv("VERCEL") and self.ai_job_mode == "redis":
            logger.error("AI_JOB_MODE=redis is not supported on Vercel; using sync jobs")
            self.ai_job_mode = "sync"
        if self.ai_job_mode == "redis" and not self.redis_url:
            # Same reasoning: never crash on import because of configuration.
            logger.error("REDIS_URL is missing while AI_JOB_MODE=redis; using sync jobs")
            self.ai_job_mode = "sync"
        # A public Vercel deployment running in development mode with the known
        # fallback secret is unsafe; warn loudly.
        if os.getenv("VERCEL") and not self.is_production:
            logger.error(
                "VERCEL deployment is not running in production mode; set ENVIRONMENT=production."
            )
        return self


settings = Settings()
