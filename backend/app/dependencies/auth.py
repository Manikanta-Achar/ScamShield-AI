from fastapi import Depends, HTTPException, Request

from app.services.auth_service import AuthService


def get_db(request: Request):
    database = request.app.state.database
    if database.db is None:
        raise HTTPException(503, "Database is unavailable")
    return database.db


def get_auth(request: Request, db=Depends(get_db)) -> AuthService:
    return AuthService(db, request.app.state.settings)


async def current_user(request: Request, auth: AuthService = Depends(get_auth)):
    return await auth.authenticate(request)
