"""Private container readiness probe; never prints configuration or exceptions."""

import os
import urllib.request


def main():
    request = urllib.request.Request("http://127.0.0.1:8000/api/ready")
    secret = os.environ.get("ORIGIN_VERIFY_SECRET", "")
    if secret:
        request.add_header("X-Origin-Verify", secret)
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=3) as response:
            return 0 if response.status == 200 else 1
    except Exception:
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
