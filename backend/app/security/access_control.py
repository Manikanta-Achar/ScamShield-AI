from uuid import UUID

from fastapi import HTTPException


def validated_id(value: str) -> str:
    try:
        return str(UUID(value))
    except ValueError:
        raise HTTPException(404, "Report not found") from None


def owner_query(user_id: str, report_id: str | None = None) -> dict:
    query = {"user_id": user_id}
    if report_id is not None:
        query["_id"] = validated_id(report_id)
    return query
