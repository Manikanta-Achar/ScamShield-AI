from datetime import timedelta

import pytest
from conftest import csrf, sign_in

from app.security.jwt_handler import encode_token

pytestmark = pytest.mark.integration


async def test_registration_login_and_logout(api):
    user = await sign_in(api.client, "MixedCase@example.com")
    assert user["email"] == "mixedcase@example.com"
    assert "password_hash" not in user
    stored = await api.db.users.find_one({"_id": user["id"]})
    assert stored["password_hash"].startswith("$argon2id$")
    assert "Test-Only-Password42!" not in str(stored)
    response = await api.client.get("/api/auth/me")
    assert response.json()["user"]["id"] == user["id"]
    response = await api.client.post("/api/auth/logout", json={})
    assert response.status_code == 200
    assert (await api.client.get("/api/auth/me")).status_code == 401


async def test_duplicate_and_invalid_credentials(logged_in):
    api = logged_in
    response = await api.client.post(
        "/api/auth/register",
        json={"name": "Duplicate", "email": "TESTER@example.com", "password": "Test-Only-Password42!"},
    )
    assert response.status_code == 409
    for email in ("tester@example.com", "missing@example.com"):
        response = await api.client.post("/api/auth/login", json={"email": email, "password": "wrong"})
        assert response.status_code == 401
        assert response.json()["detail"] == "Invalid email or password"


async def test_expired_token_and_refresh_rotation(logged_in):
    api = logged_in
    old_refresh = api.client.cookies[api.settings.refresh_cookie_name]
    sid = old_refresh.split(".", 1)[0]
    expired = encode_token(
        api.settings, purpose="access", subject=api.user["id"], lifetime=timedelta(seconds=-1), sid=sid
    )
    api.client.cookies.set(api.settings.access_cookie_name, expired, domain="testserver.local", path="/")
    assert (await api.client.get("/api/auth/me")).status_code == 401
    response = await api.client.post("/api/auth/refresh", json={})
    assert response.status_code == 200
    api.client.headers["X-CSRFToken"] = response.json()["csrf_token"]
    assert api.client.cookies[api.settings.refresh_cookie_name] != old_refresh
    assert (await api.client.get("/api/auth/me")).status_code == 200
    api.client.cookies.set(api.settings.refresh_cookie_name, old_refresh, domain="testserver.local", path="/")
    assert (await api.client.post("/api/auth/refresh", json={})).status_code == 401
    assert (await api.client.get("/api/auth/me")).status_code == 401


async def test_csrf_required_and_origin_restricted(api):
    assert (
        await api.client.post("/api/auth/login", json={"email": "test@example.com", "password": "x"})
    ).status_code == 403
    await csrf(api.client)
    response = await api.client.post(
        "/api/auth/login",
        json={"email": "test@example.com", "password": "x"},
        headers={"Origin": "https://attacker.example"},
    )
    assert response.status_code == 403
    api.client.cookies.set("csrftoken", "attacker.attacker", domain="testserver.local", path="/")
    api.client.headers["X-CSRFToken"] = "attacker.attacker"
    assert (await api.client.post("/api/auth/login", json={})).status_code == 403


async def test_auth_rate_limit(api):
    api.settings.auth_rate_limit_per_minute = 2
    await csrf(api.client)
    payload = {"email": "missing@example.com", "password": "invalid"}
    assert (await api.client.post("/api/auth/login", json=payload)).status_code == 401
    assert (await api.client.post("/api/auth/login", json=payload)).status_code == 401
    response = await api.client.post("/api/auth/login", json=payload)
    assert response.status_code == 429 and int(response.headers["Retry-After"]) > 0
