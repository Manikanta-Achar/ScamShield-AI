import asyncio
import os
from contextlib import AsyncExitStack
from unittest.mock import AsyncMock, MagicMock, Mock

import httpx
import pytest
from conftest import save_payload, sign_in
from fastapi import HTTPException
from pymongo.errors import ServerSelectionTimeoutError

from app.config.database import Database
from app.main import create_app
from app.middleware.rate_limiter import RateLimiter


def test_native_entrypoint_reuses_existing_app():
    from main import app as entrypoint

    from app.main import app

    assert entrypoint is app


@pytest.mark.parametrize("environment", ["production", "preview"])
async def test_vercel_domains_work_without_matching_manual_hosts(settings, monkeypatch, environment):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_ENV", environment)
    monkeypatch.setenv("VERCEL_PROJECT_PRODUCTION_URL", "scam-shield-ai-smoky.vercel.app")
    monkeypatch.setenv("VERCEL_URL", "scam-shield-fixture-manikanta21.vercel.app")
    settings = settings.model_copy(update={
        "app_env": "production",
        "cookie_secure": True,
        "frontend_url": "https://frontend.example.com",
        "allowed_hosts": ["configured.example.com"],
    })
    database = AsyncMock(spec=Database)
    database.ping.return_value = True
    app = create_app(settings, database=database)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app)) as client:
        assert (await client.get("https://configured.example.com/")).status_code == 200
        for hostname in ("scam-shield-ai-smoky.vercel.app", "scam-shield-fixture-manikanta21.vercel.app"):
            for path in ("/", "/api/health", "/api/ready"):
                response = await client.get("https://" + hostname + path)
                assert response.status_code == 200
        for hostname in ("unrelated-project.vercel.app", "untrusted.example.com"):
            response = await client.get(
                "https://" + hostname + "/api/health",
                headers={"X-Forwarded-Host": "scam-shield-ai-smoky.vercel.app"},
            )
            assert response.status_code == 400
    assert settings.allowed_hosts == ["configured.example.com"]


@pytest.mark.parametrize("platform", ["", "0", "1"])
async def test_platform_host_metadata_requires_vercel_deployment(settings, monkeypatch, platform):
    monkeypatch.setenv("VERCEL", platform)
    monkeypatch.setenv("VERCEL_ENV", "development" if platform == "1" else "production")
    monkeypatch.setenv("VERCEL_PROJECT_PRODUCTION_URL", "untrusted.example.com")
    monkeypatch.setenv("VERCEL_URL", "untrusted.example.com")
    app = create_app(settings)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app)) as client:
        assert (await client.get("https://untrusted.example.com/")).status_code == 400
        assert (await client.get("http://localhost/")).status_code == 200


@pytest.mark.parametrize(
    "hostname",
    [
        "*.vercel.app",
        "https://untrusted.example.com",
        "a.example.com/path",
        "a.example.com:443",
        "a.example.com,other.example.com",
    ],
)
async def test_malformed_platform_hosts_do_not_relax_host_validation(settings, monkeypatch, hostname):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_ENV", "production")
    monkeypatch.setenv("VERCEL_PROJECT_PRODUCTION_URL", hostname)
    monkeypatch.delenv("VERCEL_URL", raising=False)
    app = create_app(settings)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app)) as client:
        assert (await client.get("https://untrusted.example.com/")).status_code == 400
        assert (await client.get("https://unrelated-project.vercel.app/")).status_code == 400


async def test_pool_initialization_is_shared_and_bounded(settings, monkeypatch):
    driver = MagicMock()
    driver.admin.command = AsyncMock()
    driver.close = AsyncMock()
    factory = Mock(return_value=driver)
    monkeypatch.setattr("app.config.database.AsyncMongoClient", factory)
    settings.mongodb_max_pool_size = 10
    database = Database(settings)
    database.ensure_indexes = AsyncMock()
    await asyncio.gather(*(database.connect() for _ in range(3)))
    factory.assert_called_once()
    driver.admin.command.assert_awaited_once_with("ping")
    database.ensure_indexes.assert_awaited_once()
    options = factory.call_args.kwargs
    assert options["maxPoolSize"] == 10
    assert options["minPoolSize"] == 0
    assert options["maxIdleTimeMS"] == 60000
    assert options["waitQueueTimeoutMS"] == settings.database_timeout_ms
    await database.close()
    driver.close.assert_awaited_once()


async def test_failed_pool_is_closed_and_can_retry(settings, monkeypatch):
    failed, healthy = MagicMock(), MagicMock()
    failed.admin.command = AsyncMock(side_effect=ServerSelectionTimeoutError("synthetic failure"))
    healthy.admin.command = AsyncMock()
    failed.close = AsyncMock()
    healthy.close = AsyncMock()
    monkeypatch.setattr("app.config.database.AsyncMongoClient", Mock(side_effect=[failed, healthy]))
    database = Database(settings)
    database.ensure_indexes = AsyncMock()
    with pytest.raises(ServerSelectionTimeoutError):
        await database.connect()
    failed.close.assert_awaited_once()
    assert database.client is None and database.db is None
    await database.connect()
    assert database.client is healthy
    await database.close()


@pytest.mark.integration
async def test_production_instances_share_sessions_receipts_limits_and_cookie_security(settings):
    if not os.getenv("TEST_MONGODB_URI"):
        pytest.skip("Requires a real disposable MongoDB replica set")
    config = settings.model_copy(
        update={
            "app_env": "production",
            "frontend_url": "https://frontend.example.com",
            "allowed_hosts": ["frontend.example.com", "backend.example.com"],
            "cookie_secure": True,
            "mongodb_max_pool_size": 10,
        }
    )
    first, second = create_app(config), create_app(config)
    async with AsyncExitStack() as stack:
        await stack.enter_async_context(first.router.lifespan_context(first))
        await stack.enter_async_context(second.router.lifespan_context(second))
        client_a = await stack.enter_async_context(
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=first),
                base_url=config.frontend_url,
                headers={"Origin": config.frontend_url},
            )
        )
        client_b = await stack.enter_async_context(
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=second),
                base_url=config.frontend_url,
                headers={"Origin": config.frontend_url},
            )
        )
        try:
            for path in ("/", "/api/health", "/api/ready"):
                response = await client_a.get(path)
                assert response.status_code == 200
                assert response.headers["cache-control"] == "no-store"
            assert (await client_a.get("/docs")).status_code == 404
            await sign_in(client_a, "serverless-fixture@example.com")
            client_b.cookies.update(client_a.cookies)
            client_b.headers["X-CSRFToken"] = client_a.headers["X-CSRFToken"]
            assert (await client_b.get("/api/auth/me")).status_code == 200
            refresh = await client_b.post("/api/auth/refresh", json={})
            assert refresh.status_code == 200
            cookies = refresh.headers.get_list("set-cookie")
            assert len(cookies) == 3
            assert all("Secure" in item and "SameSite=lax" in item and "Path=/" in item for item in cookies)
            assert all("Domain=" not in item for item in cookies)
            assert sum("HttpOnly" in item for item in cookies) == 2
            client_b.headers["X-CSRFToken"] = refresh.json()["csrf_token"]
            response = await client_a.post(
                "/api/scan/text",
                json={
                    "text": "Share your OTP 458921 immediately to restore your bank account.",
                    "language": "en",
                    "consent": False,
                },
            )
            assert response.status_code == 200
            report = response.json()
            assert report["analysis_mode"] == "RULE_BASED" and report["ai_status"] == "CONSENT_DENIED"
            assert "458921" not in response.text
            assert (
                await client_b.patch("/api/user/privacy", json={"report_storage_enabled": True})
            ).status_code == 200
            saved = await client_b.post("/api/reports", json=save_payload(report))
            assert saved.status_code == 201
            assert (await client_a.get("/api/reports/" + report["id"])).status_code == 200
            assert (await client_b.get("/api/dashboard/stats")).json()["total_saved_scans"] == 1
            await RateLimiter(first.state.database.db, config).check("shared-fixture", "shared-test", 1)
            with pytest.raises(HTTPException) as limited:
                await RateLimiter(second.state.database.db, config).check("shared-fixture", "shared-test", 1)
            assert limited.value.status_code == 429
            rejected = await client_b.post(
                "/api/scan/text",
                json={"text": "Synthetic input", "language": "en", "consent": False},
                headers={"Origin": "https://untrusted.example.com"},
            )
            assert rejected.status_code == 403
            assert (await client_b.post("/api/auth/logout", json={})).status_code == 200
            assert (await client_a.get("/api/auth/me")).status_code == 401
        finally:
            assert config.mongodb_db_name.startswith("sst_")
            await first.state.database.client.drop_database(config.mongodb_db_name)
