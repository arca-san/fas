#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GitHub Releases uzerinden yeni surum olup olmadigini kontrol eder.

Her commit icin degil, yalnizca yayinlanmis release'ler icin guncelleme
onerir. Boylece master'daki ara commit'ler kullaniciyi etkilemez.

Proje bir git calisma agaciysa ve git kuruluysa guncelleme otomatik olarak
`git pull --ff-only origin master` ile alinir. Aksi halde manuel komut
onerilir.
"""

import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

LOCAL_VERSION_FILE = Path(__file__).resolve().parents[1] / "VERSION"
LATEST_RELEASE_API = "https://api.github.com/repos/arca-san/fas/releases/latest"
GIT_TIMEOUT_SECONDS = 120
MANUAL_HINT = "Kullanmaniz gereken komut: git pull origin master"
NO_GIT_HINT = "(Git yoksa: GitHub Releases sayfasindan guncel zip'i indirip klasorun uzerine yazin.)"


def _read_local_version() -> str:
    try:
        return LOCAL_VERSION_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return "0.0.0"


def _parse_version(value: str) -> tuple[int, ...]:
    value = (value or "").strip().lstrip("v")
    parts = []
    for piece in value.split("."):
        try:
            parts.append(int(piece))
        except ValueError:
            parts.append(0)
    return tuple(parts)


def _read_latest_release() -> tuple[str | None, str | None]:
    """Son release'in (tag, zip url) bilgisini dondurur."""
    try:
        request = urllib.request.Request(
            LATEST_RELEASE_API,
            headers={"User-Agent": "fas-check-update/1.0", "Accept": "application/vnd.github+json"},
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
        return data.get("tag_name"), data.get("zipball_url")
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return "no-release", None
        return None, None
    except Exception:
        return None, None


def _run_git(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Git komutunu calistirir; testler bu fonksiyonu taklit eder."""
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=GIT_TIMEOUT_SECONDS,
        check=False,
    )


def _is_git_checkout(root: Path) -> bool:
    """Git kurulu ve root bir git calisma agaci mi?"""
    if shutil.which("git") is None:
        return False
    try:
        result = _run_git(["rev-parse", "--show-toplevel"], root)
    except (OSError, subprocess.SubprocessError):
        return False
    if result.returncode != 0:
        return False
    top_level = result.stdout.strip()
    if not top_level:
        return False
    try:
        return Path(top_level).resolve() == root.resolve()
    except OSError:
        return False


def _auto_update(root: Path) -> bool:
    """Yeni surumu git ile ceker; basarili olursa True doner."""
    print("Otomatik guncelleme calistiriliyor: git pull --ff-only origin master")
    try:
        result = _run_git(["pull", "--ff-only", "origin", "master"], root)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"HATA: Otomatik guncelleme baslatilamadi: {exc}")
        return False
    if result.returncode != 0:
        print("HATA: Otomatik guncelleme basarisiz.")
        detail = (result.stderr or result.stdout or "").strip()
        if detail:
            print(detail)
        return False
    detail = (result.stdout or "").strip()
    if detail:
        print(detail)
    return True


def main() -> int:
    local = _read_local_version()
    latest, zip_url = _read_latest_release()

    if latest == "no-release":
        print(f"Henuz yayinlanmis release yok. Yerel surum: {local}")
        return 0

    if latest is None:
        print("Guncelleme kontrolu yapilamadi (ag erisimi yok).")
        return 0

    if _parse_version(latest) > _parse_version(local):
        print("UYARI: Yeni surum mevcut.")
        print(f"  Yerel : {local}")
        print(f"  Uzak  : {latest}")
        if zip_url:
            print(f"Indirme: {zip_url}")
        root = LOCAL_VERSION_FILE.parent
        if _is_git_checkout(root) and _auto_update(root):
            updated = _read_local_version()
            if _parse_version(updated) >= _parse_version(latest):
                print(f"Guncelleme tamamlandi: {updated}")
                print("Baslatici yeniden calistirilip bagimliliklar guncellenmeli.")
                return 1
            print(f"UYARI: Guncelleme alindi ama surum hala eski: {updated}")
        print(MANUAL_HINT)
        print(NO_GIT_HINT)
        return 1

    print(f"Surum guncel: {local}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
