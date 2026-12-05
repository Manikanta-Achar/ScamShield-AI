"""Explicitly opted-in, synthetic-only live Bedrock probe. Never invoked during startup."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agents.scam_agent import AIUnavailable, AnalysisInput, ScamDetectionAgent
from app.config.settings import Settings
from app.security.secure_logging import configure_logging


async def probe(settings):
    controller = ScamDetectionAgent(settings)
    try:
        result = await controller.analyse(
            AnalysisInput(
                sanitized_content="Your bank account will be blocked. Share your OTP immediately.",
                input_type="TEXT",
                language="en",
                rule_findings=[],
                url_reputation=[],
                max_tokens=settings.ai_max_tokens,
                max_steps=settings.ai_max_steps,
                max_tool_calls=settings.ai_max_tool_calls,
                cloud_consent=True,
            )
        )
        print(
            json.dumps(
                {
                    "status": "completed",
                    "live_access_verified": controller.live_access_verified,
                    "cloud_processing_used": result.cloud_processing_used,
                    "usage": result.token_usage,
                }
            )
        )
        return 0 if controller.live_access_verified else 1
    except AIUnavailable as error:
        print(
            json.dumps(
                {
                    "status": "unavailable",
                    "category": error.category,
                    "cloud_processing_used": error.cloud_processing_used,
                }
            )
        )
        return 1
    finally:
        controller.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description="A synthetic Bedrock request incurs AWS usage charges.")
    parser.add_argument("--allow-live-aws", action="store_true", help="Explicitly permit this billable test")
    args = parser.parse_args(argv)
    if not args.allow_live_aws:
        parser.error("Live AWS is disabled. Supply --allow-live-aws only after configuring AWS access.")
    settings = Settings()
    if not settings.enable_bedrock or not settings.aws_region or not settings.bedrock_model_id:
        parser.error("Set ENABLE_BEDROCK=true, AWS_REGION and BEDROCK_MODEL_ID before opting in.")
    configure_logging()
    return asyncio.run(probe(settings))


if __name__ == "__main__":
    raise SystemExit(main())
