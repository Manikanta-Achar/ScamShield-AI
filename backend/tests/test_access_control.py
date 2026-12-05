import httpx
import pytest
from conftest import save_payload, save_scan, scan, sign_in

pytestmark = pytest.mark.integration


async def test_unauthenticated_endpoints(api):
    for path in (
        "/api/auth/me",
        "/api/reports",
        "/api/user/profile",
        "/api/user/privacy",
        "/api/dashboard/stats",
    ):
        assert (await api.client.get(path)).status_code == 401


async def test_cross_user_access_and_save_rejected(logged_in):
    api = logged_in
    issued = await scan(api.client)
    saved = await save_scan(api.client, issued)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api.app), base_url="http://testserver"
    ) as other:
        await sign_in(other, "other@example.com")
        assert (await other.get("/api/reports/" + saved["id"])).status_code == 404
        assert (await other.delete("/api/reports/" + saved["id"])).status_code == 404
        assert (await other.post("/api/reports", json=save_payload(issued))).status_code == 403
        assert (await other.get("/api/reports")).json()["total"] == 0
        assert (await other.get("/api/dashboard/stats")).json()["total_saved_scans"] == 0


async def test_nosql_operators_cannot_enter_queries(logged_in):
    api = logged_in
    response = await api.client.post(
        "/api/auth/login", json={"email": {"$ne": None}, "password": {"$ne": None}}
    )
    assert response.status_code == 422
    response = await api.client.get("/api/reports", params={"search": ".*", "risk_level": "HIGH"})
    assert response.status_code == 200 and response.json()["total"] == 0
    assert (await api.client.get('/api/reports/{"$ne":null}')).status_code == 404
