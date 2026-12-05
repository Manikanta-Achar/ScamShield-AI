"""Only allowlisted operational metadata is emitted; bodies and exception text are excluded."""

import json
import logging
from datetime import UTC, datetime

LOGGER = logging.getLogger("scamshield")
ALLOWED = {
    "event",
    "request_id",
    "method",
    "route",
    "status",
    "duration_ms",
    "error_type",
    "input_tokens",
    "output_tokens",
    "model_calls",
    "tool_calls",
    "request_attempts",
}


class SafeJSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        data = {"timestamp": datetime.now(UTC).isoformat(), "level": record.levelname}
        data.update(
            {key: value for key, value in getattr(record, "safe_fields", {}).items() if key in ALLOWED}
        )
        return json.dumps(data, ensure_ascii=True)


def configure_logging() -> None:
    if not LOGGER.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(SafeJSONFormatter())
        LOGGER.addHandler(handler)
    LOGGER.setLevel(logging.INFO)
    LOGGER.propagate = False
    # HTTP clients/drivers can include URLs or command payloads at debug level.
    for name in ("httpx", "httpcore", "pymongo"):
        logging.getLogger(name).setLevel(logging.CRITICAL)
    silence_ai_libraries()


def silence_ai_libraries() -> None:
    # Provider/agent diagnostics may contain prompts or credentials. Keep only our safe metadata.
    prefixes = ("strands", "boto3", "botocore", "s3transfer", "awscrt")
    names = set(prefixes) | {
        name
        for name in logging.root.manager.loggerDict
        if any(name.startswith(prefix + ".") for prefix in prefixes)
    }
    for name in names:
        logger = logging.getLogger(name)
        logger.handlers = [logging.NullHandler()]
        logger.propagate = False
        logger.disabled = True


def audit(event: str, **fields) -> None:
    LOGGER.info(
        "", extra={"safe_fields": {"event": event, **{k: v for k, v in fields.items() if k in ALLOWED}}}
    )
