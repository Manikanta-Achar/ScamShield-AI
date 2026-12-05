import ipaddress
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

import idna

INTERNAL_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home", ".test", ".invalid")


class UnsafeURL(ValueError):
    pass


@dataclass(frozen=True)
class SafeURL:
    original: str
    domain: str
    unicode_domain: str
    is_ip: bool


def parse_safe_url(value: str) -> SafeURL:
    if len(value) > 2048 or not value.strip() or re.search(r"[\s\\\x00-\x1f\x7f]", value):
        raise UnsafeURL("Provide a valid public HTTP(S) URL or domain")
    if "://" not in value:
        # Bare domains are permitted; explicit non-HTTP schemes are never repaired.
        if ":" in value and not re.fullmatch(r"[^:]+:\d+(?:/.*)?", value):
            raise UnsafeURL("Only HTTP and HTTPS are supported")
        value = "https://" + value
    try:
        parts = urlsplit(value)
        if (
            parts.scheme.lower() not in {"http", "https"}
            or not parts.hostname
            or parts.username
            or parts.password
        ):
            raise ValueError()
        if parts.port not in {None, 80, 443}:
            raise ValueError()
        host = parts.hostname.rstrip(".").lower()
        if "%" in host or host == "localhost" or host.endswith(INTERNAL_SUFFIXES):
            raise ValueError()
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
        if address:
            if not address.is_global or address.is_multicast or address.is_unspecified:
                raise ValueError()
            if getattr(address, "ipv4_mapped", None) and not address.ipv4_mapped.is_global:
                raise ValueError()
            domain = str(address)
            unicode_domain = domain
        else:
            domain = idna.encode(host, uts46=True, std3_rules=True).decode("ascii")
            unicode_domain = idna.decode(domain)
            if "." not in domain or len(domain) > 253:
                raise ValueError()
            if domain.endswith(INTERNAL_SUFFIXES) or domain == "localhost":
                raise ValueError()
            # Reject alternate numeric IPv4 representations instead of letting a URL stack reinterpret them.
            if re.fullmatch(r"(?:0x[0-9a-f]+|[0-9.]+)", domain) or domain.rsplit(".", 1)[-1].isdigit():
                raise ValueError()
            if any(label.startswith("0x") for label in domain.split(".")) and all(
                re.fullmatch(r"(?:0x[0-9a-f]+|\d+)", label) for label in domain.split(".")
            ):
                raise ValueError()
        # No DNS lookup or request is performed, so DNS rebinding cannot produce SSRF here.
        return SafeURL(value, domain, unicode_domain, address is not None)
    except (ValueError, UnicodeError, idna.IDNAError):
        raise UnsafeURL("Only public HTTP(S) targets without credentials are permitted") from None
