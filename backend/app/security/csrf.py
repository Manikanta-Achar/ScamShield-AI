"""Session-bound signed double-submit tokens, with origin and JSON checks in middleware."""

import hmac
import secrets

from fastapi import HTTPException, Request, Response

from app.config.settings import Settings
from app.security.jwt_handler import keyed_hash


def binding(request: Request, settings: Settings) -> str:
    cookie = request.cookies.get(settings.refresh_cookie_name, "")
    return cookie.split(".", 1)[0] if "." in cookie else "anonymous"


def issue_csrf(
    response: Response, request: Request, settings: Settings, session_id: str | None = None
) -> str:
    nonce = secrets.token_urlsafe(32)
    signature = keyed_hash(f"{session_id or binding(request, settings)}:{nonce}", settings, "csrf")
    token = f"{nonce}.{signature}"
    response.set_cookie(
        settings.csrf_cookie_name,
        token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.refresh_expire_days * 86400,
        path="/",
    )
    return token


def verify_csrf(request: Request, settings: Settings) -> None:
    cookie = request.cookies.get(settings.csrf_cookie_name, "")
    header = request.headers.get("x-csrftoken", "")
    if len(cookie) > 256 or not cookie or not hmac.compare_digest(cookie, header):
        raise HTTPException(403, "CSRF verification failed")
    try:
        nonce, signature = cookie.split(".", 1)
    except ValueError:
        raise HTTPException(403, "CSRF verification failed") from None
    expected = keyed_hash(f"{binding(request, settings)}:{nonce}", settings, "csrf")
    if not nonce or not hmac.compare_digest(signature, expected):
        raise HTTPException(403, "CSRF verification failed")
