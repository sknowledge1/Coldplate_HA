"""Check how validation selects Home Assistant releases without calling PyPI."""

import json
from io import BytesIO

import pytest

from tools import ha_version


@pytest.mark.parametrize(
    ("target", "path", "version"),
    [("minimum", "/2026.12.0", "2026.12.0"), ("latest", "", "2027.3.1")],
)
def test_resolve(monkeypatch, tmp_path, target, path, version):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "hacs.json").write_text('{"homeassistant": "2026.12.0"}')

    def metadata(url, *, timeout):
        assert url == f"https://pypi.org/pypi/homeassistant{path}/json"
        info = {"version": version, "requires_python": ">=3.15.2"}
        return BytesIO(json.dumps({"info": info}).encode())

    monkeypatch.setattr(ha_version, "urlopen", metadata)
    assert ha_version.resolve(target) == (version, "3.15")


def test_reject_prerelease(monkeypatch):
    def metadata(url, *, timeout):
        return BytesIO(b'{"info": {"version": "2027.3.0b1"}}')

    monkeypatch.setattr(ha_version, "urlopen", metadata)
    with pytest.raises(ValueError, match="stable"):
        ha_version.resolve("latest")
