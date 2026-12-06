#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Uzak depodaki surum ile yerel surumu karsilastirir."""

import sys
import urllib.request
from pathlib import Path

LOCAL_VERSION_FILE = Path(__file__).resolve().parents[1] / "VERSION"
REMOTE_VERSION_URL = "https://raw.githubusercontent.com/arca-san/fas/main/VERSION"


def _read_local_version() -> str:
    try:
        return LOCAL_VERSION_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return "0.0.0"


def _read_remote_version() -> str | None:
    try:
        with urllib.request.urlopen(REMOTE_VERSION_URL, timeout=10) as response:
            return response.read().decode("utf-8").strip()
    except Exception:
        return None


def main() -> int:
    local = _read_local_version()
    remote = _read_remote_version()

    if remote is None:
        print("Guncelleme kontrolu yapilamadi (ag erisimi yok).")
        return 0

    if remote != local:
        print("UYARI: Yeni surum mevcut.")
        print(f"  Yerel : {local}")
        print(f"  Uzak  : {remote}")
        print("Guncellemek icin: git pull origin main")
        print("(Git yoksa GitHub'dan guncel zip indirip calistirin.)")
        return 1

    print(f"Surum guncel: {local}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
