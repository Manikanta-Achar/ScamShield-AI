import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from starlette.concurrency import run_in_threadpool

HASHER = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
_DUMMY_HASH = HASHER.hash(secrets.token_urlsafe(32))


async def hash_password(password: str) -> str:
    return await run_in_threadpool(HASHER.hash, password)


async def verify_password(password: str, stored: str | None) -> bool:
    try:
        result = await run_in_threadpool(HASHER.verify, stored or _DUMMY_HASH, password)
        return bool(result and stored)
    except (VerificationError, InvalidHashError):
        return False
