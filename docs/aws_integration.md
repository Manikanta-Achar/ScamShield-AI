# Amazon Bedrock and Strands integration

The production path uses official `strands-agents==1.69.0`: `Agent`, `BedrockModel`, Pydantic structured output, sequential tools and public hooks. Boto3 and Botocore are pinned to `1.44.18`. Each permitted scan creates a fresh agent named `ScamDetectionAgent` and clears its conversation afterward. The shared controller enforces concurrency and tracks process-local capability status. Conversations are never shared between scans.

## Current installation

Final completion-session status: the operator confirmed no local AWS credential/profile configuration and requested **read-only AWS checks**. `scripts/verify_aws.py --profile scamshield` returned `ProfileNotFound`; the AWS CLI is absent. Authentication, effective IAM scope, account-specific profile/model availability, invocation logging and live Nova quality remain unverified. No live inference or AI/hybrid dataset comparison was run. The read-only diagnostic is prepared to inspect STS identity, inference destinations and logging once credentials exist, without invoking a model or printing credentials.

`ENABLE_BEDROCK=false` remains the current local setting and default. Disabled startup, health checks and scans do not create AWS sessions, inspect credentials, or require a model/region. They use genuine rules and return `analysis_mode="RULE_BASED"`, `ai_status="DISABLED"`, and `privacy.cloud_processing_used=false`.

No AWS account, live credentials, infrastructure or billable requests were used in implementation. Tests run the actual SDK with Botocore Stubber and forbid live AWS HTTP transport. These verify integration behavior, not AI accuracy or live access.

From `backend`, use the existing environment:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements-ai.txt
.\venv\Scripts\python.exe -m pip check
```

AI dependencies remain optional; `requirements.txt` runs the local engine. Preserve FastAPI `0.165.1`, Starlette `1.10.0`, and OpenTelemetry API/SDK `1.45.3`. Instrumentation packages are pinned to `0.66b3`. OpenTelemetry `1.46.0` changes `get_logger` optional arguments to keyword-only and breaks this FastAPI version. No third-party package was edited. Windows Python 3.14.5 is the tested development interpreter; CI uses Python 3.12.

Container builds default to the base installation. An AI-enabled image can be prepared with `docker build --build-arg INSTALL_AI=true -t scamshield-backend-ai backend` from the repository root. This installs optional packages but does not enable AWS or supply credentials. Docker is unavailable in the current development environment, so this build option has not been executed locally.

## Future AWS activation

Obtain an AWS account, restricted role, model access/quota, and approved data-processing policy. Review the [Nova 2 Lite model card](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-2-lite.html). This adapter uses nonstreaming Bedrock Runtime Converse. Nova 2 Lite supports client tool calling but not native Bedrock JSON-schema structured output. The adapter therefore selects Strands' structured-output tool mechanism with Pydantic validation. It does not create a managed Bedrock Agent resource.

For temporary local credentials, use [AWS CLI v2 IAM Identity Center authentication](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html) after your administrator configures Identity Center and the role:

```powershell
aws configure sso --profile scamshield
aws sso login --profile scamshield
aws sts get-caller-identity --profile scamshield
```

This SSO method does not require Python AWS CRT. Other temporary methods, such as CLI `aws login`, may have additional SDK requirements; follow their current documentation. Boto3 uses `AWS_PROFILE` when supplied, otherwise its standard provider chain, including temporary environment credentials and production roles. Temporary credentials require their session token. Authentication/refresh may contact identity services only after an enabled, consented scan. Operator-defined credential processes are trusted server configuration, never model/request arguments. Do not paste long-lived keys into source or chat.

Once AWS access is ready, edit only these non-secret settings in your existing ignored `.env`:

```dotenv
AWS_PROFILE=scamshield
AWS_REGION=us-east-1
BEDROCK_MODEL_ID=us.amazon.nova-2-lite-v1:0
ENABLE_BEDROCK=true
ENABLE_RULE_BASED_FALLBACK=true
ENABLE_SENSITIVE_LOGGING=false
```

Restart the backend. An optional synthetic probe requires explicit opt-in and incurs AWS usage charges:

```powershell
.\venv\Scripts\python.exe scripts/smoke_bedrock.py --allow-live-aws
```

Without the flag it refuses before loading settings or checking credentials. It accepts no private message/image argument and prints only status, cloud-use flag and counters. It returns nonzero on failure. Successful real scans update `/api/health` only in that backend process. The separate smoke script reports its own verification; it cannot change another process's health status. Merely enabling AI does not certify live access.

## IAM and inference geography

[infrastructure/aws/iam-policy.json](../infrastructure/aws/iam-policy.json) is an uninstalled template for the exact source/profile above. Replace `REPLACE_WITH_ACCOUNT_ID`. Its only runtime action is `bedrock:InvokeModel`, which authorizes nonstreaming Converse. Model access is conditioned on the exact profile ARN. It grants no streaming, profile creation, training, storage or IAM administration. Other attached policies can broaden effective access and must be reviewed.

For this source/profile the model card lists destinations `us-east-1`, `us-east-2`, `us-west-2`. [AWS requires permission on every destination model resource](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-prereq.html). Organizational SCPs must allow each destination. This is cross-region processing, not single-region inference. The application never automatically switches models, source regions or global profiles.

Before deployment, use an operator identity with separate control-plane permissions to confirm the actual ARN, status, access, quotas and destination regions:

```powershell
aws bedrock get-inference-profile --profile scamshield --region us-east-1 --inference-profile-identifier us.amazon.nova-2-lite-v1:0 --query "{arn:inferenceProfileArn,status:status,models:models[].modelArn}"
```

The runtime policy intentionally omits `GetInferenceProfile`; use an operator profile if necessary. [AWS profile guidance](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-support.html) explains destination verification. Changing model/source/profile requires reviewing the policy. Do not replace resources with wildcards. In production leave `AWS_PROFILE` blank and use an execution role restricted to this inference policy, with trust scoped to the deployment service. No AWS keys belong in the frontend or image.

Configure AWS Budgets alerts and review quotas before live activation. Alerts notify after usage; they are not a hard spending cap. No resources, IAM policies or alerts are created by this project.

## Privacy, tools and report validation

ScamService verifies consent, validates URLs without visiting them, reapplies masking, and sends only sanitized text, input type, language, OCR confidence, grounded rule findings and validated domain observations. Account IDs, credentials, original URL query values and screenshots are excluded. Tesseract.js runs in the browser; the API accepts reviewed text and optional confidence. Masking is best-effort and cannot recognize every arbitrary secret.

The five read-only tools are `phishing_pattern_analysis`, `safe_url_analysis`, `threat_intelligence_lookup`, `trusted_organisation_verification`, and `security_recommendations`. Tools bind to the current sanitized scan. Strict argument schemas prevent substituting other content, shell commands, files, database operations or arbitrary URLs. Domain arguments must exactly match public, validated domains already in the scan. Organisation checks compare maintained configuration and never certify safety. Recommendations and Indian reporting resources are curated server-side.

VirusTotal remains opt-in and domain-only: fixed HTTPS endpoint, exact operator allowlist, consent, retries and shared rate limits. The model cannot expand its allowlist. Existing observations are reused. Unavailable/disallowed information stays `UNVERIFIED`; no-known-threats is not proof of safety. Domain queries can enter VirusTotal's public dataset, so never allow private hostnames. Suspicious submitted websites are never fetched or resolved.

Model output contains only bounded summaries, category/indicator IDs, exact evidence and short uncertainty notes. Extra fields, numeric risk scores, reputation fields, fabricated phrases, identifiable secrets, unsupported safety/reputation claims and generated URLs are rejected. Structural and phrase checks cannot prove every free-text interpretation correct. Backend weights combine unique deterministic/contextual signals, domain patterns and independently obtained reputation. AI cannot remove deterministic evidence or lower its contribution. Scores are heuristics, not accuracy, probability or safety guarantees. Live model quality and natural/mixed/romanized Kannada quality remain unverified. The separate public-synthetic local-rule diagnostic is documented in the [performance report](model_performance_report.md).

`analysis_mode="AI"` preserves the existing API contract; the UI displays **AI-Powered Analysis**. Local results show **Rule-Based Analysis**; failed AI with fallback also shows **AI Service Unavailable**. Evidence sources, language, uncertainty and actual cloud-use metadata survive signed save receipts and report history. Consent-denied local fallback returns `ai_status="CONSENT_DENIED"` with no AWS or reputation request. With no permitted engine the API rejects the request. Failed AI returns genuine local fallback or 503 with `X-Analysis-Status: UNAVAILABLE` when fallback is disabled. Before-send transport failures conservatively report cloud use because receipt of bytes by AWS cannot be established.

## Execution limits and telemetry

`MAX_INPUT_LENGTH`, `MAX_PROCESSING_SECONDS`, `MAX_CONCURRENT_AI`, `AI_MAX_TOKENS`, `AI_MAX_STEPS`, `AI_MAX_TOOL_CALLS`, `EXTERNAL_API_TIMEOUT` and `EXTERNAL_API_RETRIES` constrain actual execution. Both SDK turns and actual Converse calls are bounded. The token limit is cumulative output tokens per scan; each call shrinks `maxTokens` to the remaining budget. Actual input/output usage is tracked when returned. Input tokens are bounded indirectly by content length, tool output, history and turns; this is not a hard total input-token or monetary cap.

Public hooks enforce model/tool limits, including final structured-output submission. With three tool calls at most two other tools can run before final submission. SDK model retries are disabled. Botocore standard retries allow at most `EXTERNAL_API_RETRIES + 1` transport attempts per call with backoff. Deadline/cancellation checks precede each model/tool/transport attempt and enforce a total request cap.

SDK work runs in bounded threads outside FastAPI's event loop. In-flight synchronous requests cannot be recalled and may incur charges after the HTTP deadline. Their worker slots stay reserved until completion; cancellation prevents further requests/tools. Provider socket timeouts are bounded. Operator-defined credential processes can have their own duration.

Agent callbacks, session storage, checkpointing, direct-call recording, directory loading and background tasks are disabled. SDK/provider logs are silenced; application logs contain allowlisted status, duration, error category and call/token counts. Public OpenTelemetry configuration disables content capture and installs a NoOp provider for AI. Any preconfigured provider other than the public NoOp provider fails AI closed before AWS initialization, even if its current sampler does not record. Run without auto-instrumentation that installs another provider. This disables process tracing; no site-packages monkeypatch is used.

Review account/region [model invocation logging](https://docs.aws.amazon.com/bedrock/latest/userguide/model-invocation-logging.html): enabled Converse logging can write full input/output to CloudWatch/S3. Keep content logging disabled, restrict access, and set retention on operational logs. The application does not change AWS logging settings or delete logs. Review [data protection and retention](https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html), model-specific abuse detection and cross-region processing. Local telemetry settings do not promise immediate provider deletion or zero retention.

## Verification and evaluation

```powershell
.\venv\Scripts\python.exe -m pytest -q tests/test_bedrock_agents.py
.\venv\Scripts\python.exe -m pytest -q -m "not integration"
.\venv\Scripts\python.exe -m pip check
```

CI installs development and optional AI requirements. SDK tests explicitly block live AWS transport. Atlas integration tests use disposable `sst_*` databases for authorization, consent, receipts and transactions. The [dataset guide](../datasets/README.md) describes separate offline evaluation, coverage, latency and metrics. Four licensed public sources have now been obtained and actual local-rule metrics are published in the [performance report](model_performance_report.md). No foundation model was trained and no live AI accuracy is claimed.

SDK references: [quickstart](https://strandsagents.com/docs/user-guide/sdk/quickstart/python/), [Bedrock provider](https://strandsagents.com/docs/user-guide/sdk/model-providers/amazon-bedrock/), [Agent API](https://strandsagents.com/docs/api/python/strands.agent.agent/index), [structured output](https://strandsagents.com/docs/user-guide/sdk/agents/structured-output-behavior/). Interfaces were checked against installed SDK 1.69.0 and official documentation.
