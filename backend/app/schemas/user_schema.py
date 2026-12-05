from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from app.schemas.auth_schema import StrictModel


class PublicUser(StrictModel):
    id: str
    name: str
    email: str
    role: Literal["USER"] = "USER"
    preferred_language: Literal["en", "kn"] = "en"
    report_storage_enabled: bool = False
    created_at: datetime
    updated_at: datetime


class ProfileUpdate(StrictModel):
    name: str | None = Field(None, min_length=2, max_length=100)
    preferred_language: Literal["en", "kn"] | None = None

    @field_validator("name")
    @classmethod
    def valid_display_name(cls, value):
        if value is not None and (len(value.strip()) < 2 or any(ord(char) < 32 for char in value)):
            raise ValueError("Provide a valid display name")
        return value.strip() if value else value


class PrivacyUpdate(StrictModel):
    report_storage_enabled: bool = Field(strict=True)


def public_user(document: dict) -> PublicUser:
    return PublicUser(
        id=document["_id"], **{key: document[key] for key in PublicUser.model_fields if key != "id"}
    )
