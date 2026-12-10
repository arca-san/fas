#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tum fonlarin KAP karsilastirma olcutlerini tek tek denetler.

Her fon icin KAP fon bilgi sayfasindaki endeks adlarini ceker, sistemde
karsiligi olup olmadigina bakar ve eslesmeyenleri raporlar.

Kullanim:
    python scripts/audit_kap_benchmarks.py            # TEFAS fonlari
    python scripts/audit_kap_benchmarks.py --all      # KAP'taki tum fonlar
    python scripts/audit_kap_benchmarks.py --limit 20 # deneme

Sonuclar scraper/cache/kap_index_audit.json dosyasinda saklanir;
script tekrar calistirilinca kaldigi yerden devam eder.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scraper.kap_scraper import KAPScraper, resolve_benchmark_name  # noqa: E402

CACHE_FILE = PROJECT_ROOT / "scraper" / "cache" / "kap_index_audit.json"
REPORT_FILE = PROJECT_ROOT / "scraper" / "cache" / "kap_index_report.json"
REQUEST_DELAY_SEC = 1.0
RATE_LIMIT_SLEEP_SEC = 90


def load_cache() -> dict:
    if CACHE_FILE.exists():
        try:
            return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def save_cache(cache: dict) -> None:
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    CACHE_FILE.write_text(
        json.dumps(cache, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )


def tefas_fund_codes() -> list[str]:
    from data.fetchers import _tefas_api

    funds = _tefas_api.get_all_fonlar() or []
    codes = []
    seen = set()
    for fund in funds:
        kod = fund.get("fonKod")
        if kod and kod not in seen:
            seen.add(kod)
            codes.append(kod)
    return codes


def kap_fund_codes() -> list[str]:
    import re
    import requests

    html = requests.get(
        "https://www.kap.org.tr/tr/YatirimFonlari/YF",
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"},
    ).content.decode("utf-8", errors="replace")
    slugs = re.findall(r'href="/tr/fon-bilgileri/ozet/([^"]+)"', html)
    codes = []
    seen = set()
    for slug in slugs:
        kod = slug.split("-")[0].upper()
        if kod and kod not in seen:
            seen.add(kod)
            codes.append(kod)
    return codes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="KAP'taki tum fonlar")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--delay", type=float, default=REQUEST_DELAY_SEC)
    args = parser.parse_args()

    codes = kap_fund_codes() if args.all else tefas_fund_codes()
    if args.limit:
        codes = codes[: args.limit]

    cache = load_cache()
    scraper = KAPScraper()

    print(f"Denetlenecek fon sayisi: {len(codes)}", flush=True)
    done = 0
    for kod in codes:
        if kod in cache and cache[kod].get("names") is not None:
            continue

        raw = scraper.fetch_raw_benchmarks(kod)
        if raw is None:
            # Rate limit veya sayfa yok; tekrar denemek icin cache'e yazma
            print(f"[{kod}] alinamadi (rate limit / sayfa yok), 90 sn bekleniyor...", flush=True)
            time.sleep(RATE_LIMIT_SLEEP_SEC)
            raw = scraper.fetch_raw_benchmarks(kod)

        cache[kod] = {
            "names": [[item["ad"], item["agirlik"]] for item in raw] if raw else None,
            "fetched_at": datetime.now().isoformat(),
        }
        save_cache(cache)
        done += 1
        if done % 10 == 0:
            print(f"... {done} fon denetlendi", flush=True)
        time.sleep(args.delay)

    # Rapor
    name_counts = Counter()
    unmapped = defaultdict(set)
    mapped_sources = Counter()

    for kod, entry in cache.items():
        for name, weight in entry.get("names") or []:
            name_counts[name] += 1
            code, source = resolve_benchmark_name(name)
            if code:
                mapped_sources[source] += 1
            else:
                unmapped[name].add(kod)

    report = {
        "generated_at": datetime.now().isoformat(),
        "funds_checked": len(cache),
        "distinct_index_names": len(name_counts),
        "mapped_by_source": dict(mapped_sources),
        "unmapped": {
            name: {"count": name_counts[name], "sample_funds": sorted(funds)[:5]}
            for name, funds in sorted(unmapped.items(), key=lambda kv: -len(kv[1]))
        },
        "all_names": {
            name: count for name, count in name_counts.most_common()
        },
    }
    REPORT_FILE.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    print()
    print(f"Denetlenen fon: {report['funds_checked']}")
    print(f"Farkli endeks adi: {report['distinct_index_names']}")
    print(f"Eslesen (kaynak bazinda): {report['mapped_by_source']}")
    print(f"Eslesmeyen endeks adi: {len(unmapped)}")
    for name, funds in list(unmapped.items())[:25]:
        print(f"  - {name!r} ({len(funds)} fon, ornek: {sorted(funds)[:3]})")
    print(f"\nRapor: {REPORT_FILE.relative_to(PROJECT_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
