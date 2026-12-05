import httpx
import pytest

from app.security.safe_url import UnsafeURL, parse_safe_url
from app.services.threat_intelligence import ThreatIntelligence
from app.services.url_service import analyse_url


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "javascript:alert(1)",
        "ftp://example.com/file",
        "http://localhost",
        "http://127.0.0.1",
        "http://127.1",
        "http://2130706433",
        "http://0x7f000001",
        "http://10.0.0.1",
        "http://172.16.0.1",
        "http://192.168.0.1",
        "http://169.254.169.254/latest/meta-data",
        "http://[::1]",
        "http://[::ffff:127.0.0.1]",
        "http://[fe80::1]",
        "https://metadata.google.internal",
        "https://example.com@127.0.0.1",
        "https://user:secret@example.com",
        "https://example.com:444",
        "https://example.com\\@localhost",
        "https://%31%32%37.0.0.1",
        "https://LOCALHOST.",
    ],
)
def test_rejects_ssrf_and_unsupported_urls(url):
    with pytest.raises(UnsafeURL):
        parse_safe_url(url)


def test_valid_public_url_and_real_local_findings():
    assert parse_safe_url("example.com").domain == "example.com"
    assert parse_safe_url("https://8.8.8.8").is_ip
    result = analyse_url("https://sbi.verify-bank.example/kyc")
    assert result.reputation_status == "UNVERIFIED" and result.indicators
    assert not analyse_url("https://onlinesbi.sbi/login").indicators
    assert analyse_url("https://bit.ly/example").indicators
    assert analyse_url("https://раypal.com/").indicators


async def test_reputation_uses_only_fixed_domain_endpoint(settings):
    settings.enable_url_reputation = True
    settings.reputation_allowed_domains = ["example.com"]
    requests = []

    async def handle(request):
        requests.append(request)
        return httpx.Response(200, json={"data": {"attributes": {"last_analysis_stats": {"malicious": 2}}}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        service = ThreatIntelligence(settings, client)
        assert await service.lookup("example.com") == ("FLAGGED", True)
        assert await service.lookup("localhost") == ("UNVERIFIED", False)
    assert len(requests) == 1
    assert str(requests[0].url) == "https://www.virustotal.com/api/v3/domains/example.com"


async def test_reputation_unavailable_not_clean(settings):
    settings.enable_url_reputation = True
    settings.reputation_allowed_domains = ["example.com"]
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(503))
    ) as client:
        assert await ThreatIntelligence(settings, client).lookup("example.com") == ("UNVERIFIED", True)
