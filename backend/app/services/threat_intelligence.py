import asyncio

import httpx

from app.security.safe_url import UnsafeURL, parse_safe_url

VT_ORIGIN = "https://www.virustotal.com/api/v3/domains/"


class ThreatIntelligence:
    """Read existing domain reputation only. Never submit URLs, paths, queries, or new scans."""

    def __init__(self, settings, client: httpx.AsyncClient):
        self.settings, self.client = settings, client

    async def lookup(self, domain: str) -> tuple[str, bool]:
        try:
            parsed = parse_safe_url("https://" + domain)
        except UnsafeURL:
            return "UNVERIFIED", False
        if (
            not self.settings.enable_url_reputation
            or parsed.is_ip
            or parsed.domain not in self.settings.reputation_allowed_domains
        ):
            return "UNVERIFIED", False
        for attempt in range(self.settings.external_api_retries + 1):
            try:
                response = await self.client.get(
                    VT_ORIGIN + parsed.domain,
                    headers={"x-apikey": self.settings.virustotal_api_key.get_secret_value()},
                    timeout=self.settings.external_api_timeout,
                    follow_redirects=False,
                )
                if (
                    response.status_code in {429, 500, 502, 503, 504}
                    and attempt < self.settings.external_api_retries
                ):
                    await asyncio.sleep(0.1 * (attempt + 1))
                    continue
                if response.status_code != 200:
                    return "UNVERIFIED", True
                stats = response.json().get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
                if not stats or not all(isinstance(v, int) and v >= 0 for v in stats.values()):
                    return "UNVERIFIED", True
                if stats.get("malicious", 0) or stats.get("suspicious", 0):
                    return "FLAGGED", True
                if sum(stats.values()) > 0:
                    return "NO_KNOWN_THREATS", True
                return "UNVERIFIED", True
            except (httpx.HTTPError, ValueError, TypeError, AttributeError):
                if attempt >= self.settings.external_api_retries:
                    return "UNVERIFIED", True
        return "UNVERIFIED", True
