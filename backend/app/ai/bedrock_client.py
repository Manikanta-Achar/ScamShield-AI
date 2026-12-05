"""Lazy official Strands BedrockModel creation; no SDK imports or AWS activity when disabled."""

from app.agents.scam_agent import AIUnavailable
from app.config.aws_config import AWSModelConfig


def aws_failure(error, *, cloud_processing_used=False):
    if isinstance(error, AIUnavailable):
        return AIUnavailable(
            "AI analysis is unavailable",
            category=error.category,
            cloud_processing_used=cloud_processing_used or error.cloud_processing_used,
        )
    code = getattr(error, "response", {}).get("Error", {}).get("Code", "")
    name = type(error).__name__
    categories = {
        "ExpiredTokenException": "credentials_expired",
        "ExpiredToken": "credentials_expired",
        "AccessDeniedException": "access_denied",
        "UnrecognizedClientException": "credentials_unavailable",
        "ResourceNotFoundException": "model_unavailable",
        "ValidationException": "model_configuration",
        "ThrottlingException": "throttled",
        "ServiceUnavailableException": "provider_unavailable",
        "InternalServerException": "provider_unavailable",
        "ModelTimeoutException": "timeout",
    }
    category = categories.get(
        code,
        {
            "NoCredentialsError": "credentials_unavailable",
            "PartialCredentialsError": "credentials_unavailable",
            "ProfileNotFound": "credentials_unavailable",
            "CredentialRetrievalError": "credentials_unavailable",
            "TokenRetrievalError": "credentials_expired",
            "ReadTimeoutError": "timeout",
            "ConnectTimeoutError": "timeout",
            "EndpointConnectionError": "provider_unavailable",
            "ModelThrottledException": "throttled",
            "ModuleNotFoundError": "dependencies_missing",
            "ImportError": "dependencies_missing",
        }.get(
            name,
            "invalid_output"
            if name in {"ValidationError", "StructuredOutputException"}
            else "provider_unavailable",
        ),
    )
    return AIUnavailable(
        "AI analysis is unavailable", category=category, cloud_processing_used=cloud_processing_used
    )


class BedrockClient:
    def __init__(self, settings):
        self.settings = settings
        self.config = AWSModelConfig.from_settings(settings)

    def create_model(self, budget):
        if not self.settings.enable_bedrock:
            raise AIUnavailable("Bedrock is disabled", category="disabled")
        if not self.config.region or not self.config.model_id:
            raise AIUnavailable("Bedrock model configuration is incomplete", category="model_configuration")
        budget.check()
        try:
            import boto3
            from botocore.config import Config
            from strands.models import BedrockModel, ModelCapabilities, ModelInfo

            session = boto3.Session(profile_name=self.config.profile, region_name=self.config.region)
            credentials = session.get_credentials()
            if credentials is None:
                raise AIUnavailable("AWS credentials are unavailable", category="credentials_unavailable")
            credentials.get_frozen_credentials()
            budget.check()
            config = Config(
                connect_timeout=min(2, self.settings.external_api_timeout),
                read_timeout=self.settings.external_api_timeout,
                retries={"mode": "standard", "total_max_attempts": self.settings.external_api_retries + 1},
                max_pool_connections=1,
                signature_version="v4",
                endpoint_discovery_enabled=False,
                ignore_configured_endpoint_urls=True,
            )
            options = {}
            if "amazon.nova-2-lite" in self.config.model_id:
                # Nova 2 Lite does not support Bedrock's native JSON-schema outputConfig.
                # The official SDK's structured-output tool remains supported.
                options["model_info"] = ModelInfo(
                    capabilities=ModelCapabilities(native_structured_output=False)
                )
            model = BedrockModel(
                boto_session=session,
                boto_client_config=config,
                model_id=self.config.model_id,
                streaming=False,
                max_tokens=budget.limits.max_tokens,
                temperature=0,
                use_native_token_count=False,
                strict_tools=False,
                **options,
            )

            def check_model(params, **kwargs):
                budget.check()
                if params.get("modelId") != self.config.model_id:
                    budget.fail("model_configuration")
                budget.before_parameters(params)

            model.client.meta.events.register("before-parameter-build.bedrock-runtime.Converse", check_model)
            model.client.meta.events.register("before-send.bedrock-runtime.Converse", budget.before_send)
            model.client.meta.events.register("after-call.bedrock-runtime.Converse", budget.after_call)
            return model
        except Exception as error:
            raise aws_failure(error, cloud_processing_used=budget.transmitted) from None
