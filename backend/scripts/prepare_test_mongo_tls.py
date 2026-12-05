"""Create a short-lived local test CA/certificate; never use for production."""

import argparse
import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4


def prepare(directory: Path) -> tuple[Path, Path]:
    executable = shutil.which("openssl")
    if not executable:
        raise RuntimeError("OpenSSL is required to prepare the TLS test database")
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)

    def openssl(*arguments):
        result = subprocess.run([executable, *arguments], cwd=directory, capture_output=True, check=False)
        if result.returncode:
            raise RuntimeError("Test certificate generation or validation failed")

    openssl(
        "req",
        "-x509",
        "-newkey",
        "rsa:2048",
        "-nodes",
        "-days",
        "2",
        "-keyout",
        "ca.key",
        "-out",
        "ca.crt",
        "-subj",
        "/CN=ScamShield CI Test CA",
        "-addext",
        "basicConstraints=critical,CA:TRUE",
        "-addext",
        "keyUsage=critical,keyCertSign,cRLSign",
    )
    openssl(
        "req",
        "-new",
        "-newkey",
        "rsa:2048",
        "-nodes",
        "-keyout",
        "server.key",
        "-out",
        "server.csr",
        "-subj",
        "/CN=localhost",
    )
    (directory / "server.ext").write_text(
        "subjectAltName=DNS:localhost,IP:127.0.0.1\n"
        "extendedKeyUsage=serverAuth,clientAuth\n"
        "keyUsage=critical,digitalSignature,keyEncipherment\n"
        "basicConstraints=critical,CA:FALSE\n",
        encoding="ascii",
    )
    openssl(
        "x509",
        "-req",
        "-in",
        "server.csr",
        "-CA",
        "ca.crt",
        "-CAkey",
        "ca.key",
        "-CAcreateserial",
        "-out",
        "server.crt",
        "-days",
        "2",
        "-extfile",
        "server.ext",
    )
    openssl("verify", "-CAfile", "ca.crt", "-verify_ip", "127.0.0.1", "server.crt")
    certificate = directory / "server.pem"
    certificate.write_bytes((directory / "server.crt").read_bytes() + (directory / "server.key").read_bytes())
    for name in ("ca.key", "server.key", "server.pem"):
        (directory / name).chmod(0o600)
    return directory / "ca.crt", certificate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--github-env", action="store_true")
    args = parser.parse_args()
    if args.github_env and not os.environ.get("GITHUB_ENV"):
        parser.error("--github-env requires a GitHub Actions environment file")
    base = Path(os.environ.get("RUNNER_TEMP", Path(__file__).resolve().parents[1] / ".local"))
    directory = (args.directory or base / ("mongo-tls-" + uuid4().hex)).resolve()
    ca_file, certificate = prepare(directory)
    if args.github_env:
        uri = "mongodb://127.0.0.1:27019/?replicaSet=scamshieldtest&tls=true&tlsCAFile=" + quote(
            str(ca_file), safe=""
        )
        with Path(os.environ["GITHUB_ENV"]).open("a", encoding="utf-8") as output:
            output.write(
                f"TEST_MONGO_TLS_DIR={directory}\nTEST_MONGO_CA_FILE={ca_file}\n"
                f"TEST_MONGO_CERT_KEY_FILE={certificate}\nTEST_MONGODB_URI={uri}\n"
            )
    print("Validated short-lived MongoDB test certificate created: " + str(directory))


if __name__ == "__main__":
    main()
