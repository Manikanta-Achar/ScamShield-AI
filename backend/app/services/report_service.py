import hmac
import json
from datetime import timedelta

from fastapi import HTTPException

from app.models.scan_report import canonical_report
from app.repositories.report_repository import ReportRepository
from app.schemas.report_schema import AnalysisReport, PrivacyStatus
from app.security.jwt_handler import decode_token, encode_token, keyed_hash
from app.security.pii_masking import mask_sensitive
from app.utils.helpers import utcnow


class ReportService:
    def __init__(self, db, settings):
        self.repo, self.settings = ReportRepository(db), settings

    def digest(self, report):
        data = json.dumps(canonical_report(report), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return keyed_hash(data, self.settings, "issued-report")

    async def issue(self, report, user_id):
        if not self.settings.enable_report_storage:
            return report
        digest = self.digest(report)
        expires = utcnow() + timedelta(minutes=self.settings.scan_receipt_minutes)
        await self.repo.issue(
            {"_id": report.id, "user_id": user_id, "digest": digest, "expires_at": expires, "consumed": False}
        )
        report.save_token = encode_token(
            self.settings,
            purpose="report",
            subject=user_id,
            lifetime=timedelta(minutes=self.settings.scan_receipt_minutes),
            scan_id=report.id,
            digest=digest,
            mode=report.analysis_mode,
            classification=report.classification,
            privacy=report.privacy.model_dump(),
            detected_language=report.detected_language,
            ai_status=report.ai_status,
            uncertainty_warnings=report.uncertainty_warnings,
            token_usage=report.token_usage,
        )
        return report

    async def save(self, data, user):
        if not self.settings.enable_report_storage:
            raise HTTPException(403, "Report storage is disabled by the operator")
        if not data.consent:
            raise HTTPException(403, "Explicit storage consent is required")
        claims = decode_token(data.save_token, self.settings, "report")
        digest = self.digest(data)
        if (
            claims["sub"] != user["_id"]
            or claims.get("scan_id") != data.scan_id
            or not hmac.compare_digest(claims.get("digest", ""), digest)
        ):
            raise HTTPException(403, "Report does not match a backend-issued analysis")
        if mask_sensitive(data.sanitized_text).text != data.sanitized_text:
            raise HTTPException(422, "Report content failed secondary privacy validation")
        privacy = PrivacyStatus.model_validate(claims["privacy"])
        privacy.report_saved, privacy.content_retained = True, data.retain_content
        report = AnalysisReport(
            **canonical_report(data),
            id=data.scan_id,
            scan_id=data.scan_id,
            input_type=data.type.upper(),
            detected_language=claims.get("detected_language", data.language),
            analysis_mode=claims["mode"],
            classification=claims["classification"],
            scam_type=data.category,
            privacy=privacy,
            ai_status=claims.get("ai_status", "COMPLETED" if claims["mode"] == "AI" else "DISABLED"),
            uncertainty_warnings=claims.get("uncertainty_warnings", []),
            token_usage=claims.get("token_usage", {}),
            expires_at=utcnow() + timedelta(days=self.settings.report_retention_days),
        )
        if not data.retain_content:
            report.sanitized_text = ""
            for item in report.warning_signs:
                item.phrase = ""
        document = report.model_dump()
        document.update(
            {
                "_id": report.id,
                "user_id": user["_id"],
                "sanitized_content": report.sanitized_text,
                "privacy_status": privacy.model_dump(),
            }
        )
        document.pop("save_token", None)
        return self.from_document(await self.repo.save(user["_id"], document, digest))

    @staticmethod
    def from_document(document):
        return AnalysisReport.model_validate(
            {key: value for key, value in document.items() if key in AnalysisReport.model_fields}
        )
