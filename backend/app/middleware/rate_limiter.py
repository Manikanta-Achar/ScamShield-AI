import math
import time
from datetime import timedelta

from fastapi import HTTPException
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.security.jwt_handler import keyed_hash
from app.utils.helpers import utcnow


class RateLimiter:
    """Atomic shared MongoDB buckets. Limits apply across workers and replicas."""

    def __init__(self, db, settings):
        self.db, self.settings = db, settings

    async def check(self, identity: str, group: str, limit: int):
        window = int(time.time()) // 60
        key = keyed_hash(f"{group}:{identity}:{window}", self.settings, "rate-limit")
        query = {"_id": key}
        update = {"$inc": {"count": 1}, "$setOnInsert": {"expires_at": utcnow() + timedelta(minutes=2)}}
        try:
            result = await self.db.rate_limits.find_one_and_update(
                query, update, upsert=True, return_document=ReturnDocument.AFTER
            )
        except DuplicateKeyError:
            result = await self.db.rate_limits.find_one_and_update(
                query, {"$inc": {"count": 1}}, return_document=ReturnDocument.AFTER
            )
        if result["count"] > limit:
            retry_after = max(1, math.ceil(60 - time.time() % 60))
            raise HTTPException(429, "Request limit exceeded", headers={"Retry-After": str(retry_after)})
