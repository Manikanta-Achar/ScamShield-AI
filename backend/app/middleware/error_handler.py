from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from app.security.secure_logging import audit


def install_exception_handlers(app):
    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        # Pydantic errors normally contain `input`; returning them could echo passwords or raw messages.
        errors = [{"field": "request", "code": item["type"]} for item in exc.errors()[:10]]
        return JSONResponse({"detail": "Invalid request", "errors": errors}, status_code=422)

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=exc.headers)

    @app.exception_handler(PyMongoError)
    async def database_error(request, exc):
        audit("dependency_unavailable", error_type=type(exc).__name__)
        return JSONResponse({"detail": "Database is temporarily unavailable"}, status_code=503)

    @app.exception_handler(ResponseValidationError)
    async def invalid_response(request, exc):
        audit("response_validation_failed", error_type=type(exc).__name__)
        return JSONResponse({"detail": "Unable to produce a valid response"}, status_code=500)

    @app.exception_handler(Exception)
    async def unexpected_error(request, exc):
        audit("request_failed", error_type=type(exc).__name__)
        return JSONResponse({"detail": "An internal error occurred"}, status_code=500)
