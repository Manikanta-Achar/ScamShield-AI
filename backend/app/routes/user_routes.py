from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.dependencies.auth import current_user, get_auth, get_db
from app.repositories.user_repository import UserRepository
from app.schemas.user_schema import PrivacyUpdate, ProfileUpdate, public_user
from app.services.auth_service import AuthService
from app.utils.helpers import utcnow

router = APIRouter(prefix="/api/user", tags=["Profile and privacy"])


@router.get("/profile")
async def profile(user=Depends(current_user)):
    return {"user": public_user(user)}


@router.patch("/profile")
async def update_profile(data: ProfileUpdate, user=Depends(current_user), db=Depends(get_db)):
    fields = data.model_dump(exclude_none=True)
    updated = await UserRepository(db).update(user["_id"], fields)
    if not updated:
        raise HTTPException(401, "Authentication required")
    return {"user": public_user(updated)}


@router.get("/privacy")
async def privacy(request: Request, user=Depends(current_user)):
    settings = request.app.state.settings
    return {
        "report_storage_enabled": user["report_storage_enabled"],
        "storage_available": settings.enable_report_storage,
        "report_retention_days": settings.report_retention_days,
        "content_retention_default": False,
        "masking_limitations": "Automated masking is best-effort and does not detect every sensitive detail.",
    }


@router.patch("/privacy")
async def update_privacy(
    data: PrivacyUpdate, request: Request, user=Depends(current_user), db=Depends(get_db)
):
    if data.report_storage_enabled and not request.app.state.settings.enable_report_storage:
        raise HTTPException(403, "Report storage is disabled by the operator")
    updated = await UserRepository(db).update(user["_id"], data.model_dump())
    if not updated:
        raise HTTPException(401, "Authentication required")
    return {"report_storage_enabled": updated["report_storage_enabled"]}


@router.delete("/account")
async def delete_account(
    request: Request,
    response: Response,
    user=Depends(current_user),
    db=Depends(get_db),
    auth: AuthService = Depends(get_auth),
):
    if request.headers.get("x-confirm-account-deletion") != "DELETE":
        raise HTTPException(403, "Confirm account deletion explicitly")
    if int(utcnow().timestamp()) - request.state.auth_time > 600:
        raise HTTPException(403, "Sign in again before deleting the account")
    await UserRepository(db).delete_account(user["_id"])
    auth.clear_cookies(response)
    return {"ok": True}
