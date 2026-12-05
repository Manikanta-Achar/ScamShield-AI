"""Read-only identity, inference-profile and logging diagnostics. Never invokes a model."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config.settings import Settings
from app.security.secure_logging import configure_logging


def error_category(error):
    response = getattr(error, "response", None)
    code = response.get("Error", {}).get("Code") if isinstance(response, dict) else None
    return code or type(error).__name__


def verify(*, profile, region, model_id, session_factory=None):
    import boto3
    from botocore.config import Config

    result = {
        "profile": profile or "provider_chain",
        "region": region,
        "model_id": model_id,
        "inference_invoked": False,
        "authentication": "unverified",
        "effective_iam_scope": "not_inspected",
    }
    try:
        session = (session_factory or boto3.Session)(profile_name=profile or None, region_name=region)
        config = Config(
            connect_timeout=2,
            read_timeout=5,
            retries={"total_max_attempts": 1},
            ignore_configured_endpoint_urls=True,
        )
        with session.client("sts", config=config) as sts:
            identity = sts.get_caller_identity()
            result["authentication"] = (
                "verified" if identity.get("Arn") and identity.get("Account") else "invalid_response"
            )
        with session.client("bedrock", config=config) as bedrock:
            try:
                data = bedrock.get_inference_profile(inferenceProfileIdentifier=model_id)
                result["inference_profile"] = {
                    "status": data.get("status"),
                    "destinations": sorted(
                        {item["modelArn"].split(":")[3] for item in data.get("models", [])}
                    ),
                }
            except Exception as error:
                result["inference_profile"] = {"error_category": error_category(error)}
            try:
                data = bedrock.get_model_invocation_logging_configuration().get("loggingConfig", {})
                result["invocation_logging"] = {
                    "text_delivery_enabled": bool(data.get("textDataDeliveryEnabled")),
                    "configuration_present": bool(data),
                    "retention_policy": "requires_operator_review",
                }
            except Exception as error:
                result["invocation_logging"] = {"error_category": error_category(error), "status": "unknown"}
    except Exception as error:
        result["error_category"] = error_category(error)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile")
    parser.add_argument("--region")
    parser.add_argument("--model-id")
    args = parser.parse_args(argv)
    settings = Settings()
    configure_logging()
    result = verify(
        profile=args.profile if args.profile is not None else settings.aws_profile,
        region=args.region or settings.aws_region or "us-east-1",
        model_id=args.model_id or settings.bedrock_model_id or "us.amazon.nova-2-lite-v1:0",
    )
    print(json.dumps(result))
    return 0 if result["authentication"] == "verified" else 1


if __name__ == "__main__":
    raise SystemExit(main())
