from app.utils.helpers import utcnow


class UserRepository:
    def __init__(self, db):
        self.db = db

    async def by_email(self, email: str):
        return await self.db.users.find_one({"email": email, "deleting": False})

    async def by_id(self, user_id: str):
        return await self.db.users.find_one({"_id": user_id, "deleting": False})

    async def create(self, document: dict):
        await self.db.users.insert_one(document)
        return document

    async def update(self, user_id: str, fields: dict):
        from pymongo import ReturnDocument

        return await self.db.users.find_one_and_update(
            {"_id": user_id, "deleting": False},
            {"$set": {**fields, "updated_at": utcnow()}},
            return_document=ReturnDocument.AFTER,
        )

    async def delete_account(self, user_id: str):
        # Atlas transactions make account/data deletion atomic across instances.
        async with self.db.client.start_session() as session:

            async def remove(transaction):
                await self.db.users.delete_one({"_id": user_id}, session=transaction)
                await self.db.scan_reports.delete_many({"user_id": user_id}, session=transaction)
                await self.db.scan_receipts.delete_many({"user_id": user_id}, session=transaction)
                await self.db.refresh_sessions.delete_many({"user_id": user_id}, session=transaction)

            await session.with_transaction(remove)
