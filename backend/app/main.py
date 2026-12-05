import asyncio
import inspect
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import PyMongoError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.agents.agent_factory import create_agent
from app.config.database import Database, startup_diagnostic
from app.config.settings import Settings, get_settings
from app.middleware.error_handler import install_exception_handlers
from app.middleware.security_headers import SecurityMiddleware
from app.routes import auth_routes, dashboard_routes, health_routes, report_routes, scan_routes, user_routes
from app.security.secure_logging import audit, configure_logging


def create_app(settings: Settings | None = None, *, database=None, agent=None) -> FastAPI:
    settings = settings or get_settings()
    database = database if database is not None else Database(settings)

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        configure_logging()
        settings.validate_runtime()
        try:
            await database.connect()
            application.state.http = httpx.AsyncClient(
                timeout=settings.external_api_timeout,
                follow_redirects=False,
                trust_env=False,
                limits=httpx.Limits(max_connections=20, max_keepalive_connections=10),
            )
            audit("application_started")
            yield
        except PyMongoError as error:
            audit("database_initialization_failed", error_type=type(error).__name__)
            raise RuntimeError("Database initialization failed: " + startup_diagnostic(error)) from None
        finally:
            if application.state.agent is not None and hasattr(application.state.agent, "close"):
                closed = application.state.agent.close()
                if inspect.isawaitable(closed):
                    await closed
            if hasattr(application.state, "http"):
                await application.state.http.aclose()
            await database.close()
            audit("application_stopped")

    application = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.app_env != "production" else None,
        redoc_url=None,
        openapi_url="/openapi.json" if settings.app_env != "production" else None,
        description="Cookie-authenticated scam analysis with grounded rule findings and optional AI adapters.",
    )
    application.state.settings = settings
    application.state.database = database
    application.state.agent = (
        agent if agent is not None else (create_agent(settings) if settings.enable_bedrock else None)
    )
    application.state.ai_semaphore = asyncio.Semaphore(settings.max_concurrent_ai)
    install_exception_handlers(application)
    for router in (
        health_routes.router,
        auth_routes.router,
        scan_routes.router,
        report_routes.router,
        dashboard_routes.router,
        user_routes.router,
    ):
        application.include_router(router)
    application.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.request_hosts())
    application.add_middleware(SecurityMiddleware, settings=settings)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_url],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRFToken", "X-Confirm-Account-Deletion"],
        expose_headers=["X-Request-ID", "Retry-After", "X-Analysis-Status"],
    )
    return application


app = create_app()
