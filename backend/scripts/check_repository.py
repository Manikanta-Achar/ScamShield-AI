"""Check committed/source candidates without ever printing a matched credential value."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATTERNS = (
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,})\b"),
    re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"mongodb(?:\+srv)?://[^\s:/]+:[^\s@]+@"),
)
CREDENTIAL_SETTINGS = {
    "MONGODB_URI",
    "MONGODB_PASSWORD",
    "MONGODB_USERNAME",
    "JWT_SECRET",
    "VIRUSTOTAL_API_KEY",
    "ORIGIN_VERIFY_SECRET",
}


def main():
    output = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT,
    )
    paths = sorted(set(path for path in output.decode().split("\0") if path))
    failed = []
    for relative in paths:
        path = ROOT / relative
        if not path.is_file():
            continue
        if path.stat().st_size > 50 * 1024 * 1024:
            failed.append((relative, "oversized source file"))
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if any(pattern.search(text) for pattern in PATTERNS):
            failed.append((relative, "possible credential pattern"))
        if path.name.startswith(".env") and path.name.endswith(".example"):
            for line in text.splitlines():
                if "=" in line and not line.lstrip().startswith("#"):
                    key, value = line.split("=", 1)
                    if key.strip() in CREDENTIAL_SETTINGS and value.strip().strip("\"'"):
                        failed.append((relative, "nonempty credential template setting"))
    for relative, reason in failed:
        print(f"{relative}: {reason}")
    if failed:
        raise SystemExit(1)
    print(f"Reviewed {len(paths)} source candidates; no matched credentials or oversized files.")


if __name__ == "__main__":
    main()
