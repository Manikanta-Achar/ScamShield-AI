from uuid import uuid4

from app.utils.helpers import utcnow


def new_user(*, name: str, email: str, password_hash: str) -> dict:
    now = utcnow()
    return {
        "_id": str(uuid4()),
        "name": name,
        "email": email,
        "password_hash": password_hash,
        "role": "USER",
        "preferred_language": "en",
        "report_storage_enabled": False,
        "created_at": now,
        "updated_at": now,
        "deleting": False,
    }
