"""Non-secret model configuration. Credentials belong to Boto3's provider chain."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AWSModelConfig:
    region: str
    model_id: str
    profile: str | None = None

    @classmethod
    def from_settings(cls, settings):
        return cls(
            region=settings.aws_region,
            model_id=settings.bedrock_model_id,
            profile=settings.aws_profile or None,
        )
