from fastapi import APIRouter, Depends, Request, Response

from app.dependencies.auth import current_user, get_auth, get_db
from app.middleware.rate_limiter import RateLimiter
from app.schemas.auth_schema import LoginRequest, RegisterRequest
from app.schemas.user_schema import public_user
from app.security.csrf import issue_csrf
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


async def auth_limit(request: Request, db=Depends(get_db)):
    settings = request.app.state.settings
    peer = request.client.host if request.client else "unknown"
    await RateLimiter(db, settings).check(peer, "authentication", settings.auth_rate_limit_per_minute)


@router.get("/csrf")
async def csrf_token(request: Request, response: Response):
    return {"csrf_token": issue_csrf(response, request, request.app.state.settings)}


@router.post("/register", status_code=201, dependencies=[Depends(auth_limit)])
async def register(data: RegisterRequest, auth: AuthService = Depends(get_auth)):
    return {"user": await auth.register(data)}


@router.post("/login", dependencies=[Depends(auth_limit)])
async def login(
    data: LoginRequest, request: Request, response: Response, auth: AuthService = Depends(get_auth)
):
    return await auth.login(data, request, response)


@router.post("/refresh", dependencies=[Depends(auth_limit)])
async def refresh(request: Request, response: Response, auth: AuthService = Depends(get_auth)):
    return await auth.refresh(request, response)


@router.post("/logout")
async def logout(
    request: Request, response: Response, user=Depends(current_user), auth: AuthService = Depends(get_auth)
):
    await auth.logout(request, response)
    return {"ok": True}


@router.get("/me")
async def me(user=Depends(current_user)):
    return {"user": public_user(user)}
