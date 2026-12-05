#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Yerel ortam kontrolu.

FAS'in calismasi icin gerekli Python surumu ve temel bagimliliklarin
kurulu olup olmadigini kontrol eder. Eksik bir sey varsa uyari verir
ve cikis kodu 1 dondurur.
"""

import sys

MIN_PYTHON = (3, 10)

REQUIRED_MODULES = [
    "dash",
    "dash_bootstrap_components",
    "dash_mantine_components",
    "pandas",
    "numpy",
    "scipy",
    "statsmodels",
    "requests",
    "pyarrow",
    "pydantic",
    "jinja2",
    "yfinance",
]


def main() -> int:
    if sys.version_info < MIN_PYTHON:
        print(
            f"HATA: Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ gerekli, "
            f"mevcut: {sys.version.split()[0]}"
        )
        return 1

    missing = []
    for module in REQUIRED_MODULES:
        try:
            __import__(module)
        except Exception as exc:  # noqa: BLE001
            missing.append((module, str(exc)))

    if missing:
        print("HATA: Eksik veya bozuk bagimliliklar:")
        for module, error in missing:
            print(f"  - {module}: {error}")
        print("Cozum: pip install -r requirements.txt")
        return 1

    print("Yerel ortam kontrolu basarili.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
