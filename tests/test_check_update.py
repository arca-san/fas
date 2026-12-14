import io
import json
import subprocess
from pathlib import Path

import pytest

import scripts.check_update as cu


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeGitResult:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


@pytest.fixture
def local_version(tmp_path, monkeypatch):
    version_file = tmp_path / "VERSION"
    version_file.write_text("0.1.0", encoding="utf-8")
    monkeypatch.setattr(cu, "LOCAL_VERSION_FILE", version_file)
    return version_file


@pytest.fixture
def git_available(monkeypatch):
    monkeypatch.setattr(cu.shutil, "which", lambda name: "/usr/bin/git")


@pytest.fixture
def no_git(monkeypatch):
    monkeypatch.setattr(cu.shutil, "which", lambda name: None)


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


def test_newer_release_without_git_prints_manual_hint(local_version, monkeypatch, no_git, capsys):
    monkeypatch.setattr(cu.urllib.request, "urlopen", lambda *a, **k: _release("v0.2.0"))
    assert cu.main() == 1
    out = capsys.readouterr().out
    assert "Yeni surum mevcut" in out
    assert "git pull origin master" in out


def test_newer_release_not_a_git_checkout(local_version, monkeypatch, git_available, capsys):
    calls = []

    def fake_run_git(args, cwd):
        calls.append(args)
        return FakeGitResult(returncode=128, stderr="fatal: not a git repository")

    monkeypatch.setattr(cu, "_run_git", fake_run_git)
    monkeypatch.setattr(cu.urllib.request, "urlopen", lambda *a, **k: _release("v0.2.0"))
    assert cu.main() == 1
    assert calls == [["rev-parse", "--show-toplevel"]]
    out = capsys.readouterr().out
    assert "Otomatik guncelleme" not in out
    assert "git pull origin master" in out


def test_newer_release_nested_in_unrelated_repo_does_not_pull(local_version, monkeypatch, git_available, capsys):
    calls = []

    def fake_run_git(args, cwd):
        calls.append(args)
        return FakeGitResult(returncode=0, stdout=f"{local_version.parent.parent}\n")

    monkeypatch.setattr(cu, "_run_git", fake_run_git)
    monkeypatch.setattr(cu.urllib.request, "urlopen", lambda *a, **k: _release("v0.2.0"))
    assert cu.main() == 1
    assert calls == [["rev-parse", "--show-toplevel"]]
    out = capsys.readouterr().out
    assert "Otomatik guncelleme" not in out
    assert "git pull origin master" in out


def test_newer_release_auto_updates_in_git_checkout(local_version, monkeypatch, git_available, capsys):
    calls = []

    def fake_run_git(args, cwd):
        calls.append(args)
        if args == ["rev-parse", "--show-toplevel"]:
            return FakeGitResult(stdout=f"{local_version.parent}\n")
        if args == ["pull", "--ff-only", "origin", "master"]:
            local_version.write_text("0.2.0", encoding="utf-8")
            return FakeGitResult(stdout="Fast-forward\n")
        raise AssertionError(f"beklenmeyen git cagrisi: {args}")

    monkeypatch.setattr(cu, "_run_git", fake_run_git)
    monkeypatch.setattr(cu.urllib.request, "urlopen", lambda *a, **k: _release("v0.2.0"))
    assert cu.main() == 1
    assert calls == [
        ["rev-parse", "--show-toplevel"],
        ["pull", "--ff-only", "origin", "master"],
    ]
    out = capsys.readouterr().out
    assert "Otomatik guncelleme calistiriliyor" in out
    assert "Guncelleme tamamlandi: 0.2.0" in out


def test_newer_release_auto_update_failure_falls_back(local_version, monkeypatch, git_available, capsys):
    def fake_run_git(args, cwd):
        if args == ["rev-parse", "--show-toplevel"]:
            return FakeGitResult(stdout=f"{local_version.parent}\n")
        return FakeGitResult(returncode=1, stderr="error: local changes would be overwritten")

    monkeypatch.setattr(cu, "_run_git", fake_run_git)
    monkeypatch.setattr(cu.urllib.request, "urlopen", lambda *a, **k: _release("v0.2.0"))
    assert cu.main() == 1
    out = capsys.readouterr().out
    assert "Otomatik guncelleme basarisiz" in out
    assert "local changes would be overwritten" in out
    assert "git pull origin master" in out


def test_newer_release_auto_update_but_version_unchanged(local_version, monkeypatch, git_available, capsys):
    def fake_run_git(args, cwd):
        if args == ["rev-parse", "--show-toplevel"]:
            return FakeGitResult(stdout=f"{local_version.parent}\n")
        return FakeGitResult()

    monkeypatch.setattr(cu, "_run_git", fake_run_git)
    monkeypatch.setattr(cu.urllib.request, "urlopen", lambda *a, **k: _release("v0.2.0"))
    assert cu.main() == 1
    assert "Guncelleme alindi ama surum hala eski: 0.1.0" in capsys.readouterr().out


def test_auto_update_timeout_is_handled(local_version, monkeypatch, git_available, capsys):
    def fake_run_git(args, cwd):
        if args == ["rev-parse", "--show-toplevel"]:
            return FakeGitResult(stdout=f"{local_version.parent}\n")
        raise subprocess.TimeoutExpired(cmd="git pull", timeout=120)

    monkeypatch.setattr(cu, "_run_git", fake_run_git)
    monkeypatch.setattr(cu.urllib.request, "urlopen", lambda *a, **k: _release("v0.2.0"))
    assert cu.main() == 1
    out = capsys.readouterr().out
    assert "Otomatik guncelleme baslatilamadi" in out
    assert "git pull origin master" in out


def test_older_release_is_not_downgrade(local_version, monkeypatch, capsys):
    monkeypatch.setattr(cu.urllib.request, "urlopen", lambda *a, **k: _release("v0.0.9"))
    assert cu.main() == 0
    assert "Surum guncel: 0.1.0" in capsys.readouterr().out


def test_network_error(local_version, monkeypatch, capsys):
    monkeypatch.setattr(cu.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("boom")))
    assert cu.main() == 0
    assert "Guncelleme kontrolu yapilamadi" in capsys.readouterr().out
