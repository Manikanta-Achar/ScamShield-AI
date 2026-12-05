from datetime import timedelta

import pytest
from conftest import save_payload, save_scan, scan

from app.utils.helpers import utcnow

pytestmark = pytest.mark.integration


async def test_storage_consent_and_tamper_proof_receipt(logged_in):
    api = logged_in
    issued = await scan(api.client)
    payload = save_payload(issued)
    assert (await api.client.post("/api/reports", json=payload)).status_code == 403
    await api.client.patch("/api/user/privacy", json={"report_storage_enabled": True})
    payload["risk_level"] = "low"
    assert (await api.client.post("/api/reports", json=payload)).status_code == 403
    payload = save_payload(issued)
    payload["consent"] = False
    assert (await api.client.post("/api/reports", json=payload)).status_code == 403
    payload["consent"] = True
    payload["privacy"] = {"cloud_processing_used": True, "raw_data_stored": True}
    saved = await api.client.post("/api/reports", json=payload)
    assert saved.status_code == 201, saved.text
    result = saved.json()
    assert result["sanitized_text"] == ""
    assert not result["privacy"]["raw_data_stored"]
    assert not result["privacy"]["cloud_processing_used"]
    assert result["privacy"]["report_saved"] and not result["privacy"]["content_retained"]
    document = await api.db.scan_reports.find_one({"_id": result["id"]})
    assert document["sanitized_content"] == "" and "save_token" not in document
    # A repeated save is idempotent, and a deleted report cannot be resurrected using the receipt.
    assert (await api.client.post("/api/reports", json=payload)).status_code == 201
    assert await api.db.scan_reports.count_documents({}) == 1
    assert (await api.client.delete("/api/reports/" + result["id"])).status_code == 200
    assert (await api.client.post("/api/reports", json=payload)).status_code == 409


async def test_explicit_sanitized_content_retention_and_filters(logged_in):
    api = logged_in
    issued = await scan(api.client)
    await api.client.patch("/api/user/privacy", json={"report_storage_enabled": True})
    payload = {**save_payload(issued), "retain_content": True}
    response = await api.client.post("/api/reports", json=payload)
    assert response.status_code == 201, response.text
    assert response.json()["sanitized_text"] == issued["sanitized_text"]
    result = await api.client.get(
        "/api/reports", params={"page_size": 1, "risk_level": "HIGH", "search": "rules"}
    )
    assert result.status_code == 200 and result.json()["total"] == 1
    assert (await api.client.get("/api/reports", params={"search": ".*"})).json()["total"] == 0
    assert (
        await api.client.get("/api/reports", params={"date_from": (utcnow() + timedelta(days=1)).isoformat()})
    ).json()["total"] == 0
    assert (await api.client.get("/api/reports", params={"date_from": "2026-01-01"})).status_code == 422


async def test_dashboard_and_delete_all(logged_in):
    api = logged_in
    assert (await api.client.get("/api/dashboard/stats")).json()["total_saved_scans"] == 0
    await save_scan(api.client)
    stats = (await api.client.get("/api/dashboard/stats")).json()
    assert stats["total_saved_scans"] == 1 and stats["high_risk_scans"] == 1
    assert (
        sum(
            row["count"]
            for row in (await api.client.get("/api/dashboard/risk-distribution")).json()["distribution"]
        )
        == 1
    )
    assert len((await api.client.get("/api/dashboard/recent-scans")).json()["reports"]) == 1
    assert (await api.client.get("/api/dashboard/scam-categories")).json()["categories"][0]["count"] == 1
    assert (
        sum(row["count"] for row in (await api.client.get("/api/dashboard/scan-activity")).json()["activity"])
        == 1
    )
    assert (await api.client.delete("/api/reports")).json()["deleted"] == 1
    assert (await api.client.get("/api/dashboard/stats")).json()["total_saved_scans"] == 0


async def test_expired_reports_hidden_before_ttl_cleanup(logged_in):
    api = logged_in
    report = await save_scan(api.client)
    await api.db.scan_reports.update_one(
        {"_id": report["id"]}, {"$set": {"expires_at": utcnow() - timedelta(seconds=1)}}
    )
    assert (await api.client.get("/api/reports/" + report["id"])).status_code == 404
    assert (await api.client.get("/api/reports")).json()["total"] == 0


async def test_account_delete_requires_confirmation_and_cascades(logged_in):
    api = logged_in
    await save_scan(api.client)
    response = await api.client.patch(
        "/api/user/profile", json={"name": "Updated Explorer", "preferred_language": "kn"}
    )
    assert response.status_code == 200 and response.json()["user"]["preferred_language"] == "kn"
    assert (await api.client.delete("/api/user/account")).status_code == 403
    response = await api.client.delete("/api/user/account", headers={"X-Confirm-Account-Deletion": "DELETE"})
    assert response.status_code == 200
    for collection in ("users", "scan_reports", "scan_receipts", "refresh_sessions"):
        assert await api.db[collection].count_documents({}) == 0
    assert (await api.client.get("/api/auth/me")).status_code == 401


async def test_bulk_history_clear_revokes_pending_receipts_and_keeps_other_users_data(logged_in):
    api = logged_in
    pending = await scan(api.client)
    await api.client.patch("/api/user/privacy", json={"report_storage_enabled": True})
    assert (await api.client.delete("/api/reports")).status_code == 200
    response = await api.client.post("/api/reports", json=save_payload(pending))
    assert response.status_code == 409
    assert (await api.client.get("/api/dashboard/stats")).json()["total_saved_scans"] == 0
