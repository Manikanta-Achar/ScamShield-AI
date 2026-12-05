import secrets
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError
from pymongo.errors import ServerSelectionTimeoutError

from app.config.database import Database
from app.config.settings import Settings
from app.main import create_app


@pytest.mark.parametrize("value", ["false", "False", "0", "off"])
def test_sensitive_logging_false_is_parsed_from_dotenv(tmp_path, value):
    path = tmp_path / "safe.env"
    path.write_text("ENABLE_SENSITIVE_LOGGING=" + value + "\n", encoding="utf-8")
    assert Settings(_env_file=path).enable_sensitive_logging is False


@pytest.mark.parametrize("value", ["true", "True", "1", "on", "yes"])
def test_sensitive_logging_cannot_be_enabled_from_dotenv(tmp_path, value):
    path = tmp_path / "unsafe.env"
    path.write_text("ENABLE_SENSITIVE_LOGGING=" + value + "\n", encoding="utf-8")
    with pytest.raises(ValidationError, match="Sensitive logging cannot be enabled"):
        Settings(_env_file=path)


def test_disabled_bedrock_does_not_construct_an_agent(settings, monkeypatch):
    from unittest.mock import Mock

    factory = Mock(side_effect=AssertionError("Cloud agent must not initialize"))
    monkeypatch.setattr("app.main.create_agent", factory)
    app = create_app(settings)
    assert app.state.agent is None
    factory.assert_not_called()


def test_dotenv_path_is_independent_of_working_directory():
    from pathlib import Path

    configured = Settings.model_config["env_file"]
    assert configured == Path(__file__).resolve().parents[1] / ".env"


def test_required_runtime_configuration(settings):
    settings.validate_runtime()
    settings.jwt_secret = "short"
    # Assignment is not validated; construct a fresh object to verify the startup guard.
    incomplete = Settings(_env_file=None)
    with pytest.raises(ValueError):
        incomplete.validate_runtime()


def test_production_requires_secure_cookies_and_restricted_hosts():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_env="production", jwt_secret=secrets.token_urlsafe(64))


@pytest.mark.parametrize("hosts", [[], ["*"], ["*.vercel.app"]])
def test_production_rejects_missing_or_wildcard_hosts(hosts):
    with pytest.raises(ValidationError, match="explicit production ALLOWED_HOSTS"):
        Settings(_env_file=None, app_env="production", frontend_url="https://frontend.example.com",
                 cookie_secure=True, allowed_hosts=hosts)


@pytest.mark.parametrize(
    "query",
    [
        "ssl=false",
        "TLS=false",
        "tls=true&tls=false",
        "tlsInsecure=true",
        "tlsAllowInvalidCertificates=true",
        "tlsAllowInvalidHostnames=true",
    ],
)
def test_production_rejects_mongodb_tls_bypasses(query):
    config = Settings(
        _env_file=None,
        app_env="production",
        jwt_secret=secrets.token_urlsafe(64),
        frontend_url="https://app.example.com",
        cookie_secure=True,
        allowed_hosts=["app.example.com"],
        mongodb_uri="mongodb+srv://cluster.example.com/app?" + query,
    )
    with pytest.raises(ValueError, match="MongoDB"):
        config.validate_runtime()


def test_production_requires_tls_on_standard_mongodb_uri():
    config = Settings(
        _env_file=None,
        app_env="production",
        jwt_secret=secrets.token_urlsafe(64),
        frontend_url="https://app.example.com",
        cookie_secure=True,
        allowed_hosts=["app.example.com"],
        mongodb_uri="mongodb://db.example.com/app",
    )
    with pytest.raises(ValueError, match="explicit TLS"):
        config.validate_runtime()


def test_configuration_errors_hide_secret_values():
    secret = secrets.token_urlsafe(64)
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, app_env="production", jwt_secret=secret)
    assert secret not in str(error.value)


async def test_database_failure_fails_closed_without_leaking_uri(settings):
    database = AsyncMock(spec=Database)
    database.connect.side_effect = ServerSelectionTimeoutError(
        "Connection credentials contain private-password"
    )
    app = create_app(settings, database=database)
    with pytest.raises(RuntimeError) as error:
        async with app.router.lifespan_context(app):
            pass
    assert "private-password" not in str(error.value)
    database.close.assert_awaited_once()


@pytest.mark.integration
async def test_health_ready_and_safe_headers(api):
    for path in ("/", "/api/health", "/api/ready", "/docs", "/openapi.json"):
        response = await api.client.get(path)
        assert response.status_code == 200
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["Cache-Control"] == "no-store"
    api.app.state.database.ping = AsyncMock(return_value=False)
    response = await api.client.get("/api/ready")
    assert response.status_code == 503 and response.json() == {"status": "not_ready"}
