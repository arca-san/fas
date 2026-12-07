import io
import json
from pathlib import Path

import pytest

import scripts.check_update as cu


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


@pytest.fixture
def local_version(tmp_path, monkeypatch):
    version_file = tmp_path / "VERSION"
    version_file.write_text("0.1.0", encoding="utf-8")
    monkeypatch.setattr(cu, "LOCAL_VERSION_FILE", version_file)
    return version_file


def _release(tag):
    return FakeResponse(json.dumps({"tag_name": tag, "zipball_url": "https://example.com/z.zip"}).encode())


def test_parse_version():
    assert cu._parse_version("v0.1.0") == (0, 1, 0)
    assert cu._parse_version("0.2.0") > cu._parse_version("0.1.9")
    assert cu._parse_version("1.0") == (1, 0)
    assert cu._parse_version("") == (0,)


def test_no_release(local_version, monkeypatch, capsys):
    def fake_urlopen(request, timeout=10):
        raise cu.urllib.error.HTTPError(request.full_url, 404, "Not Found", {}, None)

    monkeypatch.setattr(cu.urllib.request, "urlopen", fake_urlopen)
    assert cu.main() == 0
    assert "Henuz yayinlanmis release yok" in capsys.readouterr().out


def test_same_version(local_version, monkeypatch, capsys):
    monkeypatch.setattr(cu.urllib.request, "urlopen", lambda *a, **k: _release("v0.1.0"))
    assert cu.main() == 0
    assert "Surum guncel: 0.1.0" in capsys.readouterr().out


def test_newer_release(local_version, monkeypatch, capsys):
    monkeypatch.setattr(cu.urllib.request, "urlopen", lambda *a, **k: _release("v0.2.0"))
    assert cu.main() == 1
    out = capsys.readouterr().out
    assert "Yeni surum mevcut" in out
    assert "git pull origin master" in out


def test_older_release_is_not_downgrade(local_version, monkeypatch, capsys):
    monkeypatch.setattr(cu.urllib.request, "urlopen", lambda *a, **k: _release("v0.0.9"))
    assert cu.main() == 0
    assert "Surum guncel: 0.1.0" in capsys.readouterr().out


def test_network_error(local_version, monkeypatch, capsys):
    monkeypatch.setattr(cu.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("boom")))
    assert cu.main() == 0
    assert "Guncelleme kontrolu yapilamadi" in capsys.readouterr().out
