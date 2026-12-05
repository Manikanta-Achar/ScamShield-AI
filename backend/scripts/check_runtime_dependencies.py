"""Fail the build before deployment if a required runtime dependency is missing."""

import importlib
import importlib.metadata
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES = {
    "fastapi": "fastapi",
    "starlette": "starlette",
    "opentelemetry-api": "opentelemetry._logs",
    "uvicorn": "uvicorn",
    "pymongo": "pymongo",
    "pydantic": "pydantic",
    "pydantic-settings": "pydantic_settings",
    "pyjwt": "jwt",
    "argon2-cffi": "argon2",
    "httpx": "httpx",
    "python-dotenv": "dotenv",
    "email-validator": "email_validator",
    "idna": "idna",
}


class RuntimeDependencyError(RuntimeError):
    pass


def exact_pins(lines):
    result = {}
    for line in lines:
        value = line.partition("#")[0].strip()
        if not value:
            continue
        name, separator, version = value.partition("==")
        if not separator or not version:
            raise RuntimeDependencyError("Core runtime dependencies must use exact version pins")
        result[re.sub(r"[-_.]+", "-", name.strip()).lower()] = version.strip()
    return result


def verify_manifest(root=ROOT):
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    declared = exact_pins(project.get("project", {}).get("dependencies", []))
    requirements = exact_pins((root / "requirements.txt").read_text(encoding="utf-8").splitlines())
    if declared != requirements:
        raise RuntimeDependencyError("pyproject.toml dependencies must match all pinned core requirements")
    if set(declared) != set(MODULES):
        raise RuntimeDependencyError("Update the runtime import check when changing core dependencies")
    return declared


def verify_installed(root=ROOT):
    for name, required in verify_manifest(root).items():
        try:
            installed = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError as error:
            raise RuntimeDependencyError(f"Missing required runtime package: {name}=={required}") from error
        if installed != required:
            raise RuntimeDependencyError(f"Runtime package {name} must remain pinned to {required}")
        try:
            importlib.import_module(MODULES[name])
        except ImportError as error:
            raise RuntimeDependencyError(
                f"Cannot import {MODULES[name]}; rebuild the runtime dependencies"
            ) from error
    # Exercise the positional call used by the pinned FastAPI telemetry wrapper.
    from opentelemetry._logs import get_logger

    get_logger("scamshield.build", "1.0.0", None)


def main():
    try:
        verify_installed()
    except (RuntimeDependencyError, TypeError) as error:
        print(f"Backend runtime dependency check failed: {error}", file=sys.stderr)
        raise SystemExit(1) from None
    print("All 13 pinned core runtime packages import successfully; telemetry API is compatible.")


if __name__ == "__main__":
    main()
