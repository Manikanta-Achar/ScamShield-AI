from fastapi import APIRouter, Depends, Request

from app.dependencies.auth import current_user, get_db
from app.middleware.rate_limiter import RateLimiter
from app.schemas.report_schema import AnalysisReport
from app.schemas.scan_schema import ScreenshotScanRequest, TextScanRequest, URLScanRequest
from app.services.report_service import ReportService
from app.services.scam_service import ScamService
from app.services.threat_intelligence import ThreatIntelligence

router = APIRouter(prefix="/api/scan", tags=["Scans"])


async def run_scan(data, input_type, request, user, db):
    settings = request.app.state.settings
    limiter = RateLimiter(db, settings)
    await limiter.check(user["_id"], "scans", settings.rate_limit_per_minute)
    service = ScamService(
        settings,
        request.app.state.agent,
        ThreatIntelligence(settings, request.app.state.http),
        request.app.state.ai_semaphore,
        limiter,
    )
    content = data.url if input_type == "URL" else data.text
    report = await service.analyse(
        content=content,
        input_type=input_type,
        language=data.language,
        consent=data.consent,
        user_id=user["_id"],
        ocr_confidence=getattr(data, "ocr_confidence", None),
    )
    return await ReportService(db, settings).issue(report, user["_id"])


@router.post("/text", response_model=AnalysisReport)
async def scan_text(data: TextScanRequest, request: Request, user=Depends(current_user), db=Depends(get_db)):
    return await run_scan(data, "TEXT", request, user, db)


@router.post("/url", response_model=AnalysisReport)
async def scan_url(data: URLScanRequest, request: Request, user=Depends(current_user), db=Depends(get_db)):
    return await run_scan(data, "URL", request, user, db)


@router.post("/screenshot", response_model=AnalysisReport)
async def scan_screenshot(
    data: ScreenshotScanRequest, request: Request, user=Depends(current_user), db=Depends(get_db)
):
    return await run_scan(data, "SCREENSHOT", request, user, db)
