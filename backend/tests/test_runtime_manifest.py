import json

import pytest
from scripts import check_runtime_dependencies as runtime


def test_manifest_rejects_an_omitted_http_client(tmp_path):
    dependencies = [
        f"{name}=={version}" for name, version in runtime.verify_manifest().items() if name != "httpx"
    ]
    (tmp_path / "pyproject.toml").write_text(
        "[project]\ndependencies = " + json.dumps(dependencies), encoding="utf-8"
    )
    (tmp_path / "requirements.txt").write_text(
        (runtime.ROOT / "requirements.txt").read_text(encoding="utf-8"), encoding="utf-8"
    )
    with pytest.raises(runtime.RuntimeDependencyError, match="match all pinned core"):
        runtime.verify_manifest(tmp_path)


def test_preflight_rejects_an_unimportable_http_client(monkeypatch):
    original = runtime.importlib.import_module

    def without_httpx(name, *args, **kwargs):
        if name == "httpx":
            raise ModuleNotFoundError("Synthetic missing httpx")
        return original(name, *args, **kwargs)

    monkeypatch.setattr(runtime.importlib, "import_module", without_httpx)
    with pytest.raises(runtime.RuntimeDependencyError, match="Cannot import httpx"):
        runtime.verify_installed()
