import re

from fastapi import HTTPException

from app.security.access_control import owner_query
from app.utils.helpers import utcnow


class ReportRepository:
    def __init__(self, db):
        self.db = db

    async def issue(self, receipt):
        async with self.db.client.start_session() as session:

            async def operation(transaction):
                user = await self.db.users.update_one(
                    {"_id": receipt["user_id"], "deleting": False},
                    {"$inc": {"activity_version": 1}},
                    session=transaction,
                )
                if not user.matched_count:
                    raise HTTPException(401, "Authentication required")
                await self.db.scan_receipts.insert_one(receipt, session=transaction)

            await session.with_transaction(operation)

    async def save(self, user_id: str, document: dict, digest: str):
        async with self.db.client.start_session() as session:

            async def operation(transaction):
                active = await self.db.users.update_one(
                    {"_id": user_id, "deleting": False, "report_storage_enabled": True},
                    {"$inc": {"activity_version": 1}},
                    session=transaction,
                )
                if not active.matched_count:
                    raise HTTPException(403, "Enable optional report storage in privacy settings first")
                existing = await self.db.scan_reports.find_one(
                    owner_query(user_id, document["_id"]), session=transaction
                )
                if existing:
                    return existing
                consumed = await self.db.scan_receipts.update_one(
                    {
                        "_id": document["_id"],
                        "user_id": user_id,
                        "digest": digest,
                        "consumed": False,
                        "expires_at": {"$gt": utcnow()},
                    },
                    {"$set": {"consumed": True}},
                    session=transaction,
                )
                if not consumed.modified_count:
                    raise HTTPException(409, "Scan receipt is expired, deleted, or already consumed")
                await self.db.scan_reports.insert_one(document, session=transaction)
                return document

            return await session.with_transaction(operation)

    def filters(self, user_id, *, risk_level=None, category=None, date_from=None, date_to=None, search=None):
        query = {**owner_query(user_id), "expires_at": {"$gt": utcnow()}}
        if risk_level:
            query["risk_level"] = risk_level
        if category:
            query["category"] = category
        if date_from or date_to:
            query["created_at"] = {}
            if date_from:
                query["created_at"]["$gte"] = date_from
            if date_to:
                query["created_at"]["$lte"] = date_to
        if search:
            # Escaped literal only: client input can never become an operator or regex program.
            query["$or"] = [
                {field: {"$regex": re.escape(search), "$options": "i"}}
                for field in ("summary", "category", "sanitized_text")
            ]
        return query

    async def list(self, user_id, page=1, page_size=20, **filters):
        query = self.filters(user_id, **filters)
        total = await self.db.scan_reports.count_documents(query)
        cursor = (
            self.db.scan_reports.find(query)
            .sort([("created_at", -1), ("_id", -1)])
            .skip((page - 1) * page_size)
            .limit(page_size)
        )
        return await cursor.to_list(length=page_size), total

    async def get(self, user_id, report_id):
        return await self.db.scan_reports.find_one(
            {**owner_query(user_id, report_id), "expires_at": {"$gt": utcnow()}}
        )

    async def delete(self, user_id, report_id):
        return await self.db.scan_reports.delete_one(owner_query(user_id, report_id))

    async def delete_all(self, user_id):
        # Expire unused receipts too, preventing pending scans from being saved after clearing history.
        await self.db.scan_receipts.update_many({"user_id": user_id}, {"$set": {"consumed": True}})
        return await self.db.scan_reports.delete_many(owner_query(user_id))

    async def aggregate(self, user_id, pipeline):
        cursor = await self.db.scan_reports.aggregate(
            [{"$match": self.filters(user_id)}, *pipeline], maxTimeMS=5000
        )
        return await cursor.to_list(length=400)
