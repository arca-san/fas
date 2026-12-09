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
    "flask",
    "flask_login",
    "sqlalchemy",
]

VERSION_CHECKS = {
    "dash": ((4, 1), (4, 5)),
    "dash_mantine_components": ((2, 0), (3, 0)),
    "dash_bootstrap_components": ((2, 0), (3, 0)),
}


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

    # Surum uyumlulugu kontrolu (DMC v3 / React 19 uyumsuzlugu onleme)
    version_errors = []
    for module, (min_ver, max_ver) in VERSION_CHECKS.items():
        try:
            imported = __import__(module)
            version = tuple(int(part) for part in imported.__version__.split(".")[:2])
        except Exception as exc:  # noqa: BLE001
            version_errors.append(f"{module}: surum okunamadi ({exc})")
            continue

        if version < min_ver or version >= max_ver:
            version_errors.append(
                f"{module}: {imported.__version__} uyumsuz "
                f"(gereken: >={min_ver[0]}.{min_ver[1]}, <{max_ver[0]}.{max_ver[1]})"
            )

    if version_errors:
        print("HATA: Uyumsuz bagimlilik surumleri:")
        for error in version_errors:
            print(f"  - {error}")
        print("Cozum: pip install --upgrade -r requirements.txt")
        return 1

    print("Yerel ortam kontrolu basarili.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
