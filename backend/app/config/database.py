"""Real PyMongo asynchronous persistence; there is no in-memory runtime fallback."""

import asyncio

from pymongo import ASCENDING, DESCENDING, AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import ConfigurationError, OperationFailure, ServerSelectionTimeoutError

from app.config.settings import Settings


def startup_diagnostic(error: Exception) -> str:
    """Return only fixed guidance, never driver text, hostnames, credentials, or topology."""
    if isinstance(error, OperationFailure):
        if error.code == 18:
            return "Atlas authentication failed; verify the database user's credentials and authSource."
        if error.code == 13:
            return "The database user lacks permission to initialize collections or indexes."
        if error.code == 11000:
            return "Existing duplicate records prevent creation of a required unique index."
        if error.code in {85, 86}:
            return "An existing index conflicts with the required definition; review its options."
    message = str(error).casefold()
    if "database name" in message and "too long" in message:
        return "Atlas rejected the database name length; use a name within the cluster's supported limit."
    if any(
        term in message
        for term in (
            "certificate_verify_failed",
            "certificate verify failed",
            "ssl handshake",
            "tls handshake",
        )
    ):
        return (
            "MongoDB TLS verification failed; check trusted certificates, system time, and TLS interception."
        )
    if any(
        term in message
        for term in (
            "getaddrinfo",
            "nxdomain",
            "dns query",
            "dns name",
            "no nameservers",
            "resolution lifetime",
            "_mongodb._tcp",
        )
    ):
        return "MongoDB DNS/SRV resolution failed; check the configured cluster hostname and DNS resolver."
    if isinstance(error, ConfigurationError):
        return "MongoDB connection settings are invalid; verify the URI format and supported options."
    if isinstance(error, ServerSelectionTimeoutError):
        return "No MongoDB server was reachable before the deadline; check Atlas network access, cluster availability, firewall, and outbound connectivity."
    return "MongoDB initialization failed; verify database access and required index permissions."


class Database:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.client: AsyncMongoClient | None = None
        self.db: AsyncDatabase | None = None
        self._connect_lock = asyncio.Lock()

    async def connect(self) -> None:
        # Native ASGI lifespan owns one pool per warm process/event loop. Repeated
        # startup callers share initialization; nothing is initialized per request.
        async with self._connect_lock:
            if self.client is not None:
                return
            self.client = AsyncMongoClient(
                self.settings.mongodb_uri.get_secret_value(),
                serverSelectionTimeoutMS=self.settings.database_timeout_ms,
                connectTimeoutMS=self.settings.database_timeout_ms,
                socketTimeoutMS=self.settings.database_timeout_ms,
                timeoutMS=self.settings.database_timeout_ms,
                waitQueueTimeoutMS=self.settings.database_timeout_ms,
                maxPoolSize=self.settings.mongodb_max_pool_size,
                minPoolSize=0,
                maxIdleTimeMS=60000,
                tz_aware=True,
                appname="ScamShield-AI",
            )
            self.db = self.client[self.settings.mongodb_db_name]
            try:
                await self.client.admin.command("ping")
                await self.ensure_indexes()
            except BaseException:
                await self.close()
                raise

    async def ensure_indexes(self) -> None:
        db = self.db
        await db.users.create_index("email", unique=True)
        await db.scan_reports.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
        await db.scan_reports.create_index([("user_id", ASCENDING), ("risk_level", ASCENDING)])
        await db.scan_reports.create_index("expires_at", expireAfterSeconds=0)
        await db.refresh_sessions.create_index("token_hash", unique=True)
        await db.refresh_sessions.create_index("user_id")
        await db.refresh_sessions.create_index("expires_at", expireAfterSeconds=0)
        # Issuance receipts contain only a keyed digest, never scan content or findings.
        await db.scan_receipts.create_index("user_id")
        await db.scan_receipts.create_index("expires_at", expireAfterSeconds=0)
        await db.rate_limits.create_index("expires_at", expireAfterSeconds=0)

    async def ping(self) -> bool:
        if self.client is None:
            return False
        try:
            await self.client.admin.command("ping")
            return True
        except Exception:
            return False

    async def close(self) -> None:
        if self.client is not None:
            await self.client.close()
        self.client = None
        self.db = None
