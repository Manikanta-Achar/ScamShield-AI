import hashlib
import hmac
import json
import secrets
from datetime import timedelta

import jwt
from fastapi import HTTPException

from app.config.settings import Settings
from app.utils.helpers import utcnow

ISSUER = "scamshield-ai"
AUDIENCE = "scamshield-api"


class UTF8JSONEncoder(json.JSONEncoder):
    """Keep bounded Kannada receipt metadata compact without changing token claims."""

    def __init__(self, *args, **kwargs):
        kwargs["ensure_ascii"] = False
        super().__init__(*args, **kwargs)


def keyed_hash(value: str, settings: Settings, purpose: str = "refresh") -> str:
    return hmac.new(
        settings.jwt_secret.get_secret_value().encode(), f"{purpose}:{value}".encode(), hashlib.sha256
    ).hexdigest()


def encode_token(settings: Settings, *, purpose: str, subject: str, lifetime: timedelta, **claims) -> str:
    now = utcnow()
    return jwt.encode(
        {
            "iss": ISSUER,
            "aud": AUDIENCE,
            "sub": subject,
            "purpose": purpose,
            "iat": now,
            "nbf": now,
            "exp": now + lifetime,
            "jti": secrets.token_hex(16),
            **claims,
        },
        settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
        json_encoder=UTF8JSONEncoder,
    )


def decode_token(token: str, settings: Settings, purpose: str) -> dict:
    try:
        claims = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            audience=AUDIENCE,
            issuer=ISSUER,
            options={"require": ["exp", "iat", "nbf", "sub", "purpose", "jti"]},
        )
        if claims.get("purpose") != purpose:
            raise jwt.InvalidTokenError()
        return claims
    except jwt.PyJWTError:
        raise HTTPException(401, "Session or verification token is invalid or expired") from None
