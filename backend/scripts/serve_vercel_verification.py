"""Loopback-only verification backend with disposable Atlas data; never deployment."""

import asyncio
import sys
from pathlib import Path
from uuid import uuid4

import uvicorn
from pymongo import AsyncMongoClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.config.settings import Settings
from app.main import create_app


def main():
    settings = Settings().model_copy(
        update={
            "app_env": "development",
            "cookie_secure": False,
            "frontend_url": "http://localhost:5177",
            "allowed_hosts": ["localhost", "127.0.0.1"],
            "enable_bedrock": False,
            "enable_url_reputation": False,
            "enable_report_storage": True,
            "mongodb_db_name": "sst_" + uuid4().hex,
            "mongodb_max_pool_size": 10,
            "origin_verify_secret": Settings(_env_file=None).origin_verify_secret,
            "auth_rate_limit_per_minute": 100,
        }
    )
    settings.validate_runtime()

    async def cleanup():
        assert settings.mongodb_db_name.startswith("sst_") and len(settings.mongodb_db_name) == 36
        async with AsyncMongoClient(
            settings.mongodb_uri.get_secret_value(), serverSelectionTimeoutMS=5000
        ) as client:
            await client.drop_database(settings.mongodb_db_name)
        print("Disposable verification database removed", flush=True)

    print("Disposable verification database: " + settings.mongodb_db_name, flush=True)
    try:
        uvicorn.run(create_app(settings), host="127.0.0.1", port=8001, access_log=False, proxy_headers=False)
    finally:
        asyncio.run(cleanup())


if __name__ == "__main__":
    main()
