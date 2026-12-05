"""Initialize only the dedicated loopback test replica set; never point this at Atlas."""

import asyncio
import os

from pymongo import AsyncMongoClient
from pymongo.errors import OperationFailure, PyMongoError


async def main():
    ca_file = os.environ.get("TEST_MONGO_CA_FILE")
    tls_options = {"tls": True, "tlsCAFile": ca_file} if ca_file else {}
    async with AsyncMongoClient(
        "mongodb://127.0.0.1:27019/?directConnection=true",
        serverSelectionTimeoutMS=1000,
        connectTimeoutMS=1000,
        **tls_options,
    ) as client:
        for _ in range(60):
            try:
                await client.admin.command("ping")
                try:
                    await client.admin.command(
                        {
                            "replSetInitiate": {
                                "_id": "scamshieldtest",
                                "members": [{"_id": 0, "host": "127.0.0.1:27019"}],
                            }
                        }
                    )
                except OperationFailure as exc:
                    if exc.code != 23:  # AlreadyInitialized
                        raise
                if (await client.admin.command("hello")).get("isWritablePrimary"):
                    print("Dedicated local MongoDB test replica set is ready.")
                    return
            except PyMongoError:
                pass
            await asyncio.sleep(0.5)
    raise SystemExit("Local test MongoDB replica set was not ready within the time limit")


if __name__ == "__main__":
    asyncio.run(main())
