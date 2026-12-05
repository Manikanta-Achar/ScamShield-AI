from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.dependencies.auth import current_user, get_db
from app.repositories.report_repository import ReportRepository
from app.services.report_service import ReportService
from app.utils.helpers import utcnow

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


async def distribution(user_id, db):
    rows = await ReportRepository(db).aggregate(
        user_id, [{"$group": {"_id": "$risk_level", "count": {"$sum": 1}}}]
    )
    counts = {row["_id"]: row["count"] for row in rows}
    return {risk: counts.get(risk, 0) for risk in ("HIGH", "MEDIUM", "LOW", "UNKNOWN")}


@router.get("/stats")
async def stats(user=Depends(current_user), db=Depends(get_db)):
    counts = await distribution(user["_id"], db)
    return {
        "total_saved_scans": sum(counts.values()),
        "high_risk_scans": counts["HIGH"],
        "medium_risk_scans": counts["MEDIUM"],
        "low_risk_scans": counts["LOW"],
        "unknown_risk_scans": counts["UNKNOWN"],
    }


@router.get("/risk-distribution")
async def risk_distribution(user=Depends(current_user), db=Depends(get_db)):
    counts = await distribution(user["_id"], db)
    return {"distribution": [{"risk_level": key, "count": value} for key, value in counts.items()]}


@router.get("/recent-scans")
async def recent_scans(
    limit: Annotated[int, Query(ge=1, le=20)] = 5, user=Depends(current_user), db=Depends(get_db)
):
    documents, _ = await ReportRepository(db).list(user["_id"], 1, limit)
    return {"reports": [ReportService.from_document(document) for document in documents]}


@router.get("/scam-categories")
async def categories(user=Depends(current_user), db=Depends(get_db)):
    rows = await ReportRepository(db).aggregate(
        user["_id"],
        [
            {"$group": {"_id": "$category", "count": {"$sum": 1}}},
            {"$sort": {"count": -1, "_id": 1}},
            {"$limit": 100},
        ],
    )
    return {"categories": [{"category": row["_id"], "count": row["count"]} for row in rows]}


@router.get("/scan-activity")
async def activity(
    days: Annotated[int, Query(ge=1, le=90)] = 7, user=Depends(current_user), db=Depends(get_db)
):
    start = utcnow().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days - 1)
    rows = await ReportRepository(db).aggregate(
        user["_id"],
        [
            {"$match": {"created_at": {"$gte": start}}},
            {
                "$group": {
                    "_id": {
                        "$dateToString": {"format": "%Y-%m-%d", "date": "$created_at", "timezone": "UTC"}
                    },
                    "count": {"$sum": 1},
                }
            },
        ],
    )
    counts = {row["_id"]: row["count"] for row in rows}
    dates = [(start + timedelta(days=index)).date().isoformat() for index in range(days)]
    return {"timezone": "UTC", "activity": [{"date": date, "count": counts.get(date, 0)} for date in dates]}
