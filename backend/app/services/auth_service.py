import secrets
from datetime import timedelta
from uuid import UUID, uuid4

from fastapi import HTTPException, Request, Response
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.models.user import new_user
from app.repositories.user_repository import UserRepository
from app.schemas.user_schema import public_user
from app.security.csrf import issue_csrf
from app.security.jwt_handler import decode_token, encode_token, keyed_hash
from app.security.password_hashing import hash_password, verify_password
from app.utils.helpers import utcnow


class AuthService:
    def __init__(self, db, settings):
        self.db, self.settings = db, settings
        self.users = UserRepository(db)

    async def register(self, data):
        document = new_user(
            name=data.name,
            email=str(data.email),
            password_hash=await hash_password(data.password.get_secret_value()),
        )
        try:
            await self.users.create(document)
        except DuplicateKeyError:
            raise HTTPException(409, "Unable to register with those details") from None
        return public_user(document)

    async def login(self, data, request, response):
        user = await self.users.by_email(str(data.email))
        if not await verify_password(
            data.password.get_secret_value(), user["password_hash"] if user else None
        ):
            raise HTTPException(401, "Invalid email or password")
        sid = str(uuid4())
        refresh = f"{sid}.{secrets.token_urlsafe(48)}"
        now = utcnow()
        await self.db.refresh_sessions.insert_one(
            {
                "_id": sid,
                "user_id": user["_id"],
                "token_hash": keyed_hash(refresh, self.settings),
                "used_hashes": [],
                "rotation_count": 0,
                "created_at": now,
                "auth_time": int(now.timestamp()),
                "expires_at": now + timedelta(days=self.settings.refresh_expire_days),
                "revoked": False,
            }
        )
        return self.set_session(user, sid, refresh, int(now.timestamp()), request, response)

    def set_session(self, user, sid, refresh, auth_time, request, response):
        settings = self.settings
        access = encode_token(
            settings,
            purpose="access",
            subject=user["_id"],
            lifetime=timedelta(minutes=settings.jwt_expire_minutes),
            sid=sid,
            auth_time=auth_time,
        )
        for name, token, max_age in (
            (settings.access_cookie_name, access, settings.jwt_expire_minutes * 60),
            (settings.refresh_cookie_name, refresh, settings.refresh_expire_days * 86400),
        ):
            response.set_cookie(
                name,
                token,
                httponly=True,
                secure=settings.cookie_secure,
                samesite=settings.cookie_samesite,
                max_age=max_age,
                path="/",
            )
        csrf = issue_csrf(response, request, settings, sid)
        return {"user": public_user(user), "csrf_token": csrf}

    async def authenticate(self, request: Request):
        token = request.cookies.get(self.settings.access_cookie_name, "")
        claims = decode_token(token, self.settings, "access")
        session = await self.db.refresh_sessions.find_one(
            {
                "_id": claims.get("sid"),
                "user_id": claims["sub"],
                "revoked": False,
                "expires_at": {"$gt": utcnow()},
            }
        )
        user = await self.users.by_id(claims["sub"]) if session else None
        if not user:
            raise HTTPException(401, "Authentication required")
        request.state.session_id = session["_id"]
        request.state.auth_time = session["auth_time"]
        return user

    async def refresh(self, request, response):
        raw = request.cookies.get(self.settings.refresh_cookie_name, "")
        try:
            sid = str(UUID(raw.split(".", 1)[0]))
        except ValueError:
            raise HTTPException(401, "Session is invalid or expired") from None
        digest = keyed_hash(raw, self.settings)
        fresh = f"{sid}.{secrets.token_urlsafe(48)}"
        session = await self.db.refresh_sessions.find_one_and_update(
            {
                "_id": sid,
                "token_hash": digest,
                "revoked": False,
                "expires_at": {"$gt": utcnow()},
                "rotation_count": {"$lt": 1000},
            },
            {
                "$set": {"token_hash": keyed_hash(fresh, self.settings)},
                "$push": {"used_hashes": digest},
                "$inc": {"rotation_count": 1},
            },
            return_document=ReturnDocument.AFTER,
        )
        if not session:
            # Replaying a consumed token revokes its entire session (including access JWTs).
            await self.db.refresh_sessions.update_one(
                {"_id": sid, "used_hashes": digest},
                {"$set": {"revoked": True}},
            )
            raise HTTPException(401, "Session is invalid or expired")
        user = await self.users.by_id(session["user_id"])
        if not user:
            raise HTTPException(401, "Authentication required")
        return self.set_session(user, sid, fresh, session["auth_time"], request, response)

    async def logout(self, request: Request, response: Response):
        await self.db.refresh_sessions.update_one(
            {"_id": request.state.session_id}, {"$set": {"revoked": True}}
        )
        self.clear_cookies(response)

    def clear_cookies(self, response):
        for name in (
            self.settings.access_cookie_name,
            self.settings.refresh_cookie_name,
            self.settings.csrf_cookie_name,
        ):
            response.delete_cookie(
                name, path="/", secure=self.settings.cookie_secure, samesite=self.settings.cookie_samesite
            )
