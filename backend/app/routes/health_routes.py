from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter(tags=["Health"])


@router.get("/")
async def root():
    return {"name": "ScamShield AI", "version": "1.0.0", "api_version": "v1"}


@router.get("/api/health")
async def health(request: Request):
    settings, agent = request.app.state.settings, request.app.state.agent
    live = bool(agent is not None and getattr(agent, "live_access_verified", False) is True)
    bedrock = "disabled" if not settings.enable_bedrock else ("live_verified" if live else "configured")
    return {
        "status": "ok",
        "capabilities": {
            "rule_based_available": settings.enable_rule_based_fallback,
            "bedrock": bedrock,
            "bedrock_live_access_verified": live,
            "url_reputation": "enabled" if settings.enable_url_reputation else "disabled",
        },
    }


@router.get("/api/ready")
async def ready(request: Request):
    is_ready = await request.app.state.database.ping()
    return JSONResponse(
        {"status": "ready" if is_ready else "not_ready"}, status_code=200 if is_ready else 503
    )
