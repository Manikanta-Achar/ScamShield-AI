"""Native Vercel entrypoint; reuse the same application as local Uvicorn."""

from app.main import app

__all__ = ["app"]
