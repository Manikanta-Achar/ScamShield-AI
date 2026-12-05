"""Integration tests use a real disposable MongoDB replica set, never a fake database."""

import os
import secrets
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio

from app.config.settings import Settings
from app.main import create_app
from app.models.scan_report import canonical_report
from app.schemas.report_schema import AnalysisReport


@pytest.fixture
def settings():
    return Settings(
        _env_file=None,
        app_env="test",
        jwt_secret=secrets.token_urlsafe(64),
        mongodb_uri=os.getenv("TEST_MONGODB_URI", "mongodb://127.0.0.1:27019/?replicaSet=scamshieldtest"),
        # Atlas shared tiers limit database names to 38 UTF-8 bytes.
        mongodb_db_name="sst_" + uuid4().hex,
        enable_report_storage=True,
        auth_rate_limit_per_minute=100,
        rate_limit_per_minute=100,
        report_rate_limit_per_minute=100,
    )


@pytest_asyncio.fixture
async def api(settings):
    if not os.getenv("TEST_MONGODB_URI"):
        pytest.skip("Set TEST_MONGODB_URI to a real MongoDB replica set for integration tests")
    app = create_app(settings)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            context = SimpleNamespace(app=app, client=client, db=app.state.database.db, settings=settings)
            yield context
        await app.state.database.client.drop_database(settings.mongodb_db_name)


async def csrf(client):
    response = await client.get("/api/auth/csrf")
    assert response.status_code == 200
    client.headers["X-CSRFToken"] = response.json()["csrf_token"]


async def sign_in(client, email="tester@example.com"):
    await csrf(client)
    password = "Test-Only-Password42!"
    response = await client.post(
        "/api/auth/register", json={"name": "Test Explorer", "email": email, "password": password}
    )
    assert response.status_code == 201, response.text
    response = await client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    client.headers["X-CSRFToken"] = response.json()["csrf_token"]
    return response.json()["user"]


@pytest_asyncio.fixture
async def logged_in(api):
    api.user = await sign_in(api.client)
    return api


async def scan(client, text="Your bank account will be blocked within 2 hours. Share your OTP immediately."):
    response = await client.post("/api/scan/text", json={"text": text, "language": "en", "consent": True})
    assert response.status_code == 200, response.text
    return response.json()


def save_payload(report):
    canonical = canonical_report(AnalysisReport.model_validate(report))
    canonical["risk_level"] = canonical["risk_level"].lower()
    return {**canonical, "scan_id": report["scan_id"], "save_token": report["save_token"], "consent": True}


async def save_scan(client, report=None):
    report = report or await scan(client)
    response = await client.patch("/api/user/privacy", json={"report_storage_enabled": True})
    assert response.status_code == 200
    response = await client.post("/api/reports", json=save_payload(report))
    assert response.status_code == 201, response.text
    return response.json()
