"""Exercise the real FastAPI telemetry/middleware chain to catch dependency API breaks."""

import httpx
import pytest
from pymongo.errors import ConfigurationError, OperationFailure, ServerSelectionTimeoutError

from app.config.database import startup_diagnostic
from app.main import create_app


@pytest.mark.parametrize(
    "path,expected",
    [
        ("/", 200),
        ("/api/health", 200),
        ("/docs", 200),
        ("/openapi.json", 200),
        ("/favicon.ico", 404),
    ],
)
async def test_real_http_stack_does_not_fail_in_native_telemetry(settings, path, expected):
    # ASGITransport intentionally skips lifespan here; these routes have no DB dependency.
    # Separate real-Mongo integration tests exercise lifespan/readiness/authentication.
    app = create_app(settings)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.get(path)
    assert response.status_code == expected
    assert "get_logger" not in response.text


@pytest.mark.parametrize(
    "error,fragment",
    [
        (OperationFailure("sensitive provider text", code=18), "authentication failed"),
        (OperationFailure("sensitive provider text", code=13), "lacks permission"),
        (OperationFailure("sensitive provider text", code=11000), "duplicate records"),
        (OperationFailure("sensitive provider text", code=85), "index conflicts"),
        (ConfigurationError("sensitive provider text"), "settings are invalid"),
        (
            OperationFailure("Database name sensitive provider text is too long", code=8000),
            "database name length",
        ),
        (
            ServerSelectionTimeoutError("certificate verify failed; sensitive provider text"),
            "TLS verification failed",
        ),
        (
            ServerSelectionTimeoutError("getaddrinfo failed; sensitive provider text"),
            "DNS/SRV resolution failed",
        ),
        (ServerSelectionTimeoutError("sensitive provider text"), "No MongoDB server was reachable"),
    ],
)
def test_database_diagnostics_are_useful_and_sanitized(error, fragment):
    result = startup_diagnostic(error)
    assert fragment in result
    assert "sensitive provider text" not in result
