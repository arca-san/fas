#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GitHub Releases uzerinden yeni surum olup olmadigini kontrol eder.

Her commit icin degil, yalnizca yayinlanmis release'ler icin guncelleme
onerir. Boylece master'daki ara commit'ler kullaniciyi etkilemez.
"""

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

LOCAL_VERSION_FILE = Path(__file__).resolve().parents[1] / "VERSION"
LATEST_RELEASE_API = "https://api.github.com/repos/arca-san/fas/releases/latest"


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
        print("Kullanmaniz gereken komut: git pull origin master")
        print("(Git yoksa: GitHub Releases sayfasindan guncel zip'i indirip klasorun uzerine yazin.)")
        return 1

    print(f"Surum guncel: {local}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
