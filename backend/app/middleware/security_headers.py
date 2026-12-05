import asyncio
import hmac
import time
from uuid import uuid4

from fastapi import HTTPException, Request
from starlette.responses import JSONResponse

from app.security.csrf import verify_csrf
from app.security.secure_logging import audit


class SecurityMiddleware:
    def __init__(self, app, settings):
        self.app, self.settings = app, settings
        self.active = 0

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        settings = self.settings
        request = Request(scope)
        request_id, start = str(uuid4()), time.monotonic()
        status, started = 500, False

        async def secure_send(message):
            nonlocal status, started
            if message["type"] == "http.response.start":
                started, status = True, message["status"]
                headers = list(message.get("headers", []))
                headers.extend(
                    [
                        (b"x-request-id", request_id.encode()),
                        (b"x-content-type-options", b"nosniff"),
                        (b"x-frame-options", b"DENY"),
                        (b"referrer-policy", b"no-referrer"),
                        (b"cache-control", b"no-store"),
                        (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
                    ]
                )
                if settings.app_env == "production":
                    headers.append((b"strict-transport-security", b"max-age=31536000; includeSubDomains"))
                    headers.append(
                        (b"content-security-policy", b"default-src 'none'; frame-ancestors 'none'")
                    )
                message["headers"] = headers
            await send(message)

        if self.active >= settings.max_concurrent_requests:
            return await JSONResponse({"detail": "Server is busy"}, status_code=503)(
                scope, receive, secure_send
            )
        self.active += 1
        try:
            async with asyncio.timeout(settings.max_processing_seconds):
                secret = settings.origin_verify_secret.get_secret_value()
                if secret and not hmac.compare_digest(request.headers.get("x-origin-verify", ""), secret):
                    raise HTTPException(403, "Origin access denied")
                if request.method not in {"GET", "HEAD", "OPTIONS"}:
                    origin = request.headers.get("origin")
                    if origin is not None and origin != settings.frontend_url:
                        raise HTTPException(403, "Origin is not allowed")
                    if (
                        request.method != "DELETE"
                        and request.headers.get("content-type", "").split(";", 1)[0].lower()
                        != "application/json"
                    ):
                        raise HTTPException(
                            415, "Only application/json is accepted; image uploads are not supported"
                        )
                    verify_csrf(request, settings)
                try:
                    content_length = int(request.headers.get("content-length", "0"))
                except ValueError:
                    raise HTTPException(400, "Invalid Content-Length") from None
                if content_length < 0 or content_length > settings.max_body_bytes:
                    raise HTTPException(413, "Request body is too large")
                chunks, total = [], 0
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    body = message.get("body", b"")
                    total += len(body)
                    if total > settings.max_body_bytes:
                        raise HTTPException(413, "Request body is too large")
                    chunks.append(body)
                    if not message.get("more_body", False):
                        break
                consumed = False

                async def replay():
                    nonlocal consumed
                    if not consumed:
                        consumed = True
                        return {"type": "http.request", "body": b"".join(chunks), "more_body": False}
                    return await receive()

                await self.app(scope, replay, secure_send)
        except HTTPException as exc:
            if not started:
                await JSONResponse({"detail": exc.detail}, status_code=exc.status_code, headers=exc.headers)(
                    scope, receive, secure_send
                )
        except TimeoutError:
            if not started:
                await JSONResponse({"detail": "Request processing timed out"}, status_code=504)(
                    scope, receive, secure_send
                )
        finally:
            self.active -= 1
            route = getattr(scope.get("route"), "path", "unmatched")
            audit(
                "http_request",
                request_id=request_id,
                method=request.method,
                route=route,
                status=status,
                duration_ms=round((time.monotonic() - start) * 1000),
            )
