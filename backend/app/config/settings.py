"""Environment-only configuration. No credentials are generated or persisted here."""

import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import parse_qs, urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        case_sensitive=False,
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_name: str = "ScamShield-AI"
    app_env: Literal["development", "test", "production"] = "development"
    host: str = "127.0.0.1"
    port: int = Field(8000, ge=1, le=65535)
    mongodb_uri: SecretStr = SecretStr("")
    mongodb_db_name: str = Field("scamshield", pattern=r"^[A-Za-z0-9_-]{1,63}$")
    database_timeout_ms: int = Field(5000, ge=100, le=30000)
    mongodb_max_pool_size: int = Field(50, ge=1, le=50)
    jwt_secret: SecretStr = SecretStr("")
    jwt_algorithm: Literal["HS256"] = "HS256"
    jwt_expire_minutes: int = Field(30, ge=1, le=60)
    refresh_expire_days: int = Field(7, ge=1, le=30)
    frontend_url: str = "http://localhost:5173"
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    access_cookie_name: str = "scamshield_access"
    refresh_cookie_name: str = "scamshield_refresh"
    csrf_cookie_name: str = "csrftoken"
    allowed_hosts: list[str] = ["localhost", "127.0.0.1", "testserver"]
    origin_verify_secret: SecretStr = SecretStr("")
    enable_bedrock: bool = False
    enable_url_reputation: bool = False
    enable_rule_based_fallback: bool = True
    enable_report_storage: bool = False
    enable_sensitive_logging: bool = False
    aws_profile: str = ""
    aws_region: str = ""
    bedrock_model_id: str = ""
    virustotal_api_key: SecretStr = SecretStr("")
    reputation_allowed_domains: list[str] = []
    max_input_length: int = Field(10000, ge=100, le=10000)
    max_body_bytes: int = Field(65536, ge=1024, le=262144)
    max_processing_seconds: float = Field(30, ge=1, le=60)
    external_api_timeout: float = Field(5, ge=0.1, le=15)
    external_api_retries: int = Field(1, ge=0, le=2)
    max_concurrent_requests: int = Field(32, ge=1, le=256)
    max_concurrent_ai: int = Field(2, ge=1, le=16)
    ai_max_tokens: int = Field(1200, ge=100, le=4000)
    ai_max_steps: int = Field(3, ge=1, le=5)
    ai_max_tool_calls: int = Field(3, ge=0, le=5)
    rate_limit_per_minute: int = Field(20, ge=1, le=1000)
    auth_rate_limit_per_minute: int = Field(10, ge=1, le=100)
    report_rate_limit_per_minute: int = Field(20, ge=1, le=1000)
    external_rate_limit_per_minute: int = Field(5, ge=1, le=100)
    report_retention_days: int = Field(30, ge=1, le=365)
    scan_receipt_minutes: int = Field(15, ge=1, le=30)
    max_urls_per_scan: int = Field(5, ge=1, le=10)

    @field_validator("enable_sensitive_logging")
    @classmethod
    def validate_sensitive_logging(cls, value: bool) -> bool:
        # BaseSettings parses .env strings (including "false") before enforcing the policy.
        if value:
            raise ValueError("Sensitive logging cannot be enabled")
        return value

    @model_validator(mode="after")
    def validate_security(self):
        origin = urlsplit(self.frontend_url)
        if origin.scheme not in {"http", "https"} or not origin.hostname or origin.path not in {"", "/"}:
            raise ValueError("FRONTEND_URL must be a single HTTP(S) origin")
        if origin.username or origin.password or origin.query or origin.fragment:
            raise ValueError("FRONTEND_URL must not contain credentials, parameters, or a fragment")
        self.frontend_url = self.frontend_url.rstrip("/")
        if self.cookie_samesite == "none" and not self.cookie_secure:
            raise ValueError("SameSite=None requires Secure cookies")
        if self.app_env == "production":
            if not self.cookie_secure or origin.scheme != "https":
                raise ValueError("Production requires HTTPS and Secure cookies")
            if (
                not self.allowed_hosts
                or any("*" in host for host in self.allowed_hosts)
                or self.allowed_hosts == ["localhost", "127.0.0.1", "testserver"]
            ):
                raise ValueError("Configure explicit production ALLOWED_HOSTS")
        return self

    def validate_runtime(self) -> None:
        secret = self.jwt_secret.get_secret_value()
        if len(secret) < 48 or len(set(secret)) < 16:
            raise ValueError("Set JWT_SECRET to a strong random secret of at least 48 characters")
        uri = self.mongodb_uri.get_secret_value()
        if not uri.startswith(("mongodb://", "mongodb+srv://")):
            raise ValueError("Set MONGODB_URI to a MongoDB connection string")
        if self.enable_url_reputation and not self.virustotal_api_key.get_secret_value():
            raise ValueError("VIRUSTOTAL_API_KEY is required when reputation is enabled")
        if self.enable_bedrock and (not self.aws_region or not self.bedrock_model_id):
            raise ValueError("AWS_REGION and BEDROCK_MODEL_ID are required for Bedrock")
        if self.app_env == "production":
            options = {
                key.casefold(): [value.casefold() for value in values]
                for key, values in parse_qs(urlsplit(uri).query, keep_blank_values=True).items()
            }
            if any(value != "true" for key in ("tls", "ssl") for value in options.get(key, [])):
                raise ValueError("MongoDB TLS must not be disabled in production")
            if any(
                value != "false"
                for key in ("tlsinsecure", "tlsallowinvalidcertificates", "tlsallowinvalidhostnames")
                for value in options.get(key, [])
            ):
                raise ValueError("MongoDB certificate verification is required in production")
            if uri.startswith("mongodb://") and not any(
                options.get(key) == ["true"] for key in ("tls", "ssl")
            ):
                raise ValueError("Production MongoDB connections require explicit TLS or an SRV URI")

    def request_hosts(self) -> list[str]:
        """Include exact platform-assigned domains, never request-supplied headers."""
        hosts = list(self.allowed_hosts)
        if os.getenv("VERCEL") != "1" or os.getenv("VERCEL_ENV") not in {"production", "preview"}:
            return hosts
        hostname_pattern = (
            r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
            r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
        )
        for name in ("VERCEL_PROJECT_PRODUCTION_URL", "VERCEL_URL"):
            hostname = os.getenv(name, "").lower()
            if re.fullmatch(hostname_pattern, hostname, flags=re.ASCII) and hostname not in hosts:
                hosts.append(hostname)
        return hosts


@lru_cache
def get_settings() -> Settings:
    return Settings()
