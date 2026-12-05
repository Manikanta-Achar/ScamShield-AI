from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.dependencies.auth import current_user, get_db
from app.middleware.rate_limiter import RateLimiter
from app.repositories.report_repository import ReportRepository
from app.schemas.report_schema import AnalysisReport, SaveReportRequest
from app.schemas.scan_schema import RiskLevel
from app.services.report_service import ReportService

router = APIRouter(prefix="/api/reports", tags=["Saved reports"])


@router.post("", response_model=AnalysisReport, status_code=201)
async def save_report(
    data: SaveReportRequest, request: Request, user=Depends(current_user), db=Depends(get_db)
):
    settings = request.app.state.settings
    await RateLimiter(db, settings).check(
        user["_id"], "report_creation", settings.report_rate_limit_per_minute
    )
    return await ReportService(db, settings).save(data, user)


@router.get("")
async def list_reports(
    page: Annotated[int, Query(ge=1, le=1000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    risk_level: RiskLevel | None = None,
    category: Annotated[str | None, Query(max_length=120)] = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    search: Annotated[str | None, Query(max_length=100)] = None,
    user=Depends(current_user),
    db=Depends(get_db),
):
    if any(value is not None and value.tzinfo is None for value in (date_from, date_to)):
        raise HTTPException(422, "Date filters require timezone information")
    if date_from and date_to and date_from > date_to:
        raise HTTPException(422, "Invalid date range")
    documents, total = await ReportRepository(db).list(
        user["_id"],
        page,
        page_size,
        risk_level=risk_level,
        category=category,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )
    return {
        "reports": [ReportService.from_document(document) for document in documents],
        "page": page,
        "page_size": page_size,
        "total": total,
        "has_more": page * page_size < total,
    }


@router.delete("")
async def delete_history(user=Depends(current_user), db=Depends(get_db)):
    result = await ReportRepository(db).delete_all(user["_id"])
    return {"deleted": result.deleted_count}


@router.get("/{report_id}", response_model=AnalysisReport)
async def get_report(report_id: str, user=Depends(current_user), db=Depends(get_db)):
    document = await ReportRepository(db).get(user["_id"], report_id)
    if not document:
        raise HTTPException(404, "Report not found")
    return ReportService.from_document(document)


@router.delete("/{report_id}")
async def delete_report(report_id: str, user=Depends(current_user), db=Depends(get_db)):
    result = await ReportRepository(db).delete(user["_id"], report_id)
    if not result.deleted_count:
        raise HTTPException(404, "Report not found")
    return {"ok": True}
