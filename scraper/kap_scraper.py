#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KAP.org.tr benchmark scraper.

KAP fon detay sayfasindaki "Fon Karşılaştırma Ölçütü" tablosundan
benchmark/endeks verilerini HTTP (Next.js RSC) üzerinden çeker.
Sonuçları JSON cache'e yazar (24 saat TTL).
"""

import json
import logging
import os
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

import requests

_FUND_LIST_CACHE: dict[str, str] = {}
_FUND_LIST_HTML: Optional[str] = None

logger = logging.getLogger(__name__)

CACHE_DIR = Path(__file__).parent / "cache"
CACHE_FILE = CACHE_DIR / "benchmarks.json"
CACHE_TTL_HOURS = 24

KAP_FUND_LIST_URL = "https://www.kap.org.tr/tr/YatirimFonlari/YF"


_TR_FOLD = str.maketrans({
    "ı": "i", "İ": "i", "ş": "s", "Ş": "s", "ğ": "g", "Ğ": "g",
    "ü": "u", "Ü": "u", "ö": "o", "Ö": "o", "ç": "c", "Ç": "c",
    "â": "a", "Â": "a", "î": "i", "Î": "i", "û": "u", "Û": "u",
})


def _norm_name(value: str) -> str:
    """Karsilastirma olcutu adini benchmark eslesmesi icin normalize et."""
    value = (value or "").strip().translate(_TR_FOLD).lower()
    value = value.replace("endeksi", "")
    value = re.sub(r"^[%\d.,\s]+", "", value)
    return " ".join(value.split())


# KAP'ta gecen ancak config/benchmarks.py'deki adlarla birebir eslesmeyen
# endeks adlari icin acik ikame (alias) eslesmeleri.
# Anahtar: normalize edilmis KAP adi, Deger: sistemdeki benchmark kodu.
KAP_INDEX_ALIASES = {
    # BIST hisse endeksleri
    "bist 100 getiri": "XU100.IS",
    "bist 100": "XU100.IS",
    "bist-100 getiri": "XU100.IS",
    "bist 100-30 getiri": "XU030.IS",
    "bist 30 getiri": "XU030.IS",
    "bist-30 getiri": "XU030.IS",
    "bist tüm-100 getiri": "XUTUM.IS",
    "bist tüm getiri": "XUTUM.IS",
    "bist sinai getiri": "XU100.IS",
    "bist gıda içecek getiri": "XU100.IS",
    "bist elektrik getiri (xelkt_cfnn tltl)": "XU100.IS",
    "bist katılım 50 getiri": "XU100.IS",
    "bist katılım tüm getiri": "XU100.IS",
    "%80 bist 100 getiri": "XU100.IS",
    "35 bist teknoloji ağırlık sınırlamalı getiri (xtkjs_g)": "XU100.IS",
    # KYD varyantlari
    "bist kyd altın fiyat ağırlıklı ortalama": "ATORT",
    "bist-kyd altın fiyat ağırlıklı ortalama": "ATORT",
    "bist-kyd altın": "ATKAP",
    "bist-kyd repo (brüt)": "REPBR",
    "bist kyd repo (brüt)": "REPBR",
    "bist-kyd repo brüt": "REPBR",
    "bist kyd repo brüt": "REPBR",
    "bist-kyd o/n repo brüt": "REPBR",
    "bist-kyd 1 aylık mevduat tl": "MEVTL",
    "bist-kyd 1aylık mevduat tl": "MEVTL",
    "bist- kyd 1 aylık mevduat usd": "MEVUS",
    "bist-kyd 1 aylık mevduat usd": "MEVUS",
    "bist-kyd 1 aylık kar payı": "KARTL",
    "bist-kyd 1 aylık kar payı tl": "KARTL",
    "bist-kyd 1 aylık kar payı (tl)": "KARTL",
    "bist-kyd 1 aylık kar payı usd": "KARUS",
    "1 aylık kar payı usd": "KARUS",
    "bist-kyd kamu eurobond usd (tl)": "EUSTL",
    "bist-kyd kamu eurobond usd": "EBUSD",
    "bist- kyd kamu eurobond (usd-tl)": "EUSTL",
    "bist-kyd ösba sabit": "OSABT",
    "bist-kyd osba sabit": "OSABT",
    "bist ösba değişken": "ODEGS",
    "bist-kyd özel sektör kira sertifikaları": "KOZEL",
    "bist-kyd ozel sektor kira sert.": "KOZEL",
    "bist-kyd kamu kira sertifikaları": "KDEVL",
    "bist-kyd di̇bs 91 gün": "TD91G",
    "bist-kyd dibs 91 gün": "TD91G",
    "bist-kyd di̇bs tüm": "TDTUM",
    "bist-kyd dibs tüm": "TDTUM",
    "bist-kyd tüfe": "TTUFE",
    # Yabanci endeksler: hisse senedi karisimiyla temsil edilir
    "msci türkiye": "XU100.IS",
    "garanti bbva iklim getiri (gbnie)": "XU100.IS",
    "bis 100 getiri": "XU100.IS",
    "dynamic food & beverage intellidex getiri (dzftr)": "FHISE",
    "nasdaq us benchmark aerospace and defense total return index (nqusb502010) net total return": "FHISE",
    "solactive global uranium & nuclear components total return index (solurant)": "FHISE",
}


def resolve_benchmark_name(name: str) -> tuple[Optional[str], str]:
    """KAP endeks adini sistemdeki benchmark koduna esle.

    Returns
    -------
    (code, source)
        source: "exact" | "alias" | "keyword" | None
    """
    normalized = _norm_name(name)

    from config.benchmarks import BIST_KYD_ENDEXLER
    from config.yahoo_benchmarks import YAHOO_BENCHMARKS

    name_to_code = {_norm_name(b["ad"]): b["kod"] for b in BIST_KYD_ENDEXLER}
    name_to_code.update({_norm_name(b["ad"]): b["kod"] for b in YAHOO_BENCHMARKS})

    code = name_to_code.get(normalized)
    if code:
        return code, "exact"

    # Acik alias ikameleri
    code = KAP_INDEX_ALIASES.get(normalized)
    if code:
        return code, "alias"

    # Contains bazli eslesme
    for known_name, known_code in name_to_code.items():
        if known_name and (known_name in normalized or normalized in known_name):
            return known_code, "exact"

    code = _map_kap_name_to_code(name)
    if code:
        return code, "keyword"

    return None, None


def _map_kap_name_to_code(name: str) -> Optional[str]:
    """KAP karsilastirma olcutu adini mevcut benchmark koduna esle.

    Tam eslesme bulunamadiginda anahtar kelime bazli eslesme yapar.
    """
    low = _norm_name(name)

    # Yahoo / BIST endeksleri
    if "bist 30" in low or "bist-30" in low or "bist30" in low:
        return "XU030.IS"
    if "bist tum" in low or "bist-tum" in low:
        return "XUTUM.IS"
    if ("bist" in low or "borsa istanbul" in low) and "kyd" not in low:
        return "XU100.IS"

    # Yabanci hisse endeksleri
    if "nasdaq 100" in low or "nasdaq-100" in low or "ndx" in low:
        return "^NDX"
    if "nasdaq" in low:
        return "^IXIC"
    if "dow jones" in low:
        return "^DJI"
    if "ftse" in low and "all world" in low:
        return "FHISE"
    if any(k in low for k in ("msci", "ftse", "solactive", "stoxx", "indxx",
                              "s&p", "reality shares", "nyse", "russell", "foxberry",
                              "morningstar", "mvis")):
        return "FHISE"
    if "surdurulebilirlik 30" in low:
        return "XU030.IS"
    if "healthcare" in low or "select sector" in low:
        return "FHISE"
    if "temiz enerji" in low:
        return "XU100.IS"
    if any(k in low for k in ("ak portfoy", "halkbank", "yapi kredi portfoy", "reuters koc")):
        return "XU100.IS"
    if "ortaklik payi" in low:
        return "XU100.IS"
    if "bloomberg" in low:
        if any(k in low for k in ("subindex", "commodity", "energy", "metals")):
            return "ATKAP"
        return "FHISE"

    # Gumus / kiymetli maden / emtia
    if any(k in low for k in ("gumus", "silver", "xag")):
        return "ATKAP"
    if any(k in low for k in ("emtia", "commodity", "brent", "petrol", "crude",
                              "altin", "gold", "gsci")):
        return "ATKAP"

    # Yabanci tahvil / sukuk
    if any(k in low for k in ("treasury", "sukuk", "us govt", "bond index")):
        return "EBUSD"

    # Repo
    if "repo" in low:
        if "net" in low:
            return "REPNT"
        return "REPBR"

    # Altin
    if "altın" in low or "altin" in low:
        if "ağırlıklı" in low or "agirlikli" in low or "ortalama" in low:
            return "ATORT"
        return "ATKAP"

    # Hisse
    if "hisse" in low:
        return "FHISE"

    # Mevduat
    if "mevduat" in low:
        if "usd" in low:
            return "MEVUS"
        if "eur" in low:
            return "MEVEU"
        return "MEVTL"

    # Kar payi
    if "kar payı" in low or "kar payi" in low:
        if "usd" in low:
            return "KARUS"
        if "eur" in low:
            return "KAREU"
        return "KARTL"

    # TÜFE
    if "tüfe" in low or "tufe" in low:
        return "TTUFE"

    # ÖSBA
    if "ösba" in low or "osba" in low:
        if "değişken" in low or "degisken" in low:
            return "ODEGS"
        return "OSABT"

    # Eurobond
    if "eurobond" in low:
        if "usd" in low and "(tl)" in low:
            return "EUSTL"
        if "usd" in low:
            return "EBUSD"
        if "eur" in low and "(tl)" in low:
            return "EEUTL"
        if "eur" in low:
            return "EBEUR"
        return "EBUSD"

    # Kira sertifikalari
    if "kira sertifika" in low or "kamu sertifika" in low:
        if "özel" in low or "ozel" in low:
            return "KOZEL"
        return "KDEVL"

    # KYD turevleri
    if "ost" in low:
        if "degisken" in low:
            return "ODEGS"
        if "sabit" in low:
            return "OSABT"
    if "o/n" in low:
        return "REPBR"
    if "bono" in low or "dibs" in low or ("kyd" in low and "gun" in low):
        if "91" in low:
            return "TD91G"
        if "182" in low:
            return "T182G"
        if "365" in low:
            return "T365G"
        if "547" in low:
            return "T547G"
    if "sertfika" in low:  # yaygin yazim hatasi
        return "KOZEL" if "ozel" in low else "KDEVL"

    # Sirket/ozel portfoy endeksleri -> BIST 100 ikamesi
    if "sirketleri" in low:
        return "XU100.IS"

    # Yabanci sektorel endeksler
    if "agriculture" in low:
        return "ATKAP"
    if "clean energy" in low or "semiconductor" in low:
        return "FHISE"

    # DIBS / kamu iç borçlanma
    if (
        "dibs" in low
        or "borçlanma" in low
        or "borclanma" in low
        or "kamu iç" in low
        or "kamu dis" in low
    ):
        if "91" in low:
            return "TD91G"
        if "182" in low:
            return "T182G"
        if "365" in low:
            return "T365G"
        if "547" in low:
            return "T547G"
        if "kısa" in low or "kisa" in low:
            return "TKISA"
        if "orta" in low:
            return "TORTA"
        if "uzun" in low:
            return "TUZUN"
        if "tüm" in low or "tum" in low:
            return "TDTUM"
        return "TD91G"

    return None


class KAPScraper:
    """KAP benchmark scraper (HTTP tabanli)."""

    def __init__(self, cache_file: Optional[Path] = None, ttl_hours: int = CACHE_TTL_HOURS):
        self.cache_file = Path(cache_file) if cache_file is not None else CACHE_FILE
        self.ttl_hours = ttl_hours
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        self._fund_path_cache: dict[str, str] = {}

    def get_cached(self, fund_code: str) -> Optional[list]:
        """Cache'den benchmark verisi al (TTL kontrolü ile)."""
        if not self.cache_file.exists():
            return None

        try:
            with open(self.cache_file, "r", encoding="utf-8") as f:
                cache = json.load(f)
        except (json.JSONDecodeError, IOError):
            return None

        entry = cache.get(fund_code.upper())
        if not entry:
            return None

        try:
            fetched_at = datetime.fromisoformat(entry.get("fetched_at", ""))
        except ValueError:
            return None

        if datetime.now() - fetched_at > timedelta(hours=self.ttl_hours):
            logger.info("Cache suresi dolmus (%s), yeniden cekilecek", fund_code)
            return None

        logger.info("Cache'den alindi (%s): %s benchmark", fund_code, len(entry.get("benchmarks", [])))
        return entry.get("benchmarks")

    def save_cache(self, fund_code: str, benchmarks: list):
        """Benchmark verisini cache'e yaz."""
        try:
            with open(self.cache_file, "r", encoding="utf-8") as f:
                cache = json.load(f)
        except (json.JSONDecodeError, IOError):
            cache = {}

        cache[fund_code.upper()] = {
            "benchmarks": benchmarks,
            "fetched_at": datetime.now().isoformat(),
        }

        with open(self.cache_file, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)

        logger.info("Cache'e yazildi (%s): %s benchmark", fund_code, len(benchmarks))

    def _find_fund_slug(self, fund_code: str) -> Optional[str]:
        """KAP fon listesinden fon koduna ait slug'i bul."""
        code = fund_code.lower().strip()
        if code in self._fund_path_cache:
            return self._fund_path_cache[code]

        global _FUND_LIST_HTML
        if _FUND_LIST_HTML is None:
            for attempt in range(3):
                try:
                    response = requests.get(
                        KAP_FUND_LIST_URL,
                        timeout=30,
                        headers={"User-Agent": "Mozilla/5.0"},
                    )
                    if response.status_code == 429:
                        time.sleep(2 ** attempt)
                        continue
                    response.raise_for_status()
                    _FUND_LIST_HTML = response.content.decode("utf-8", errors="replace")
                    break
                except Exception as exc:
                    logger.warning("KAP fon listesi alinamadi: %s", exc)
                    time.sleep(1)
            if _FUND_LIST_HTML is None:
                return None

        html = _FUND_LIST_HTML
        pattern = re.compile(
            r'href="/tr/fon-bilgileri/ozet/(' + re.escape(code) + r'-[^"]+)"',
            re.IGNORECASE,
        )
        match = pattern.search(html)
        if not match:
            logger.warning("KAP fon listesinde %s icin slug bulunamadi", fund_code)
            return None

        slug = match.group(1)
        self._fund_path_cache[code] = slug
        return slug

    def fetch_raw_benchmarks(self, fund_code: str, retries: int = 3) -> Optional[list]:
        """KAP sayfasindaki karsilastirma olcutu satirlarini ham olarak ceker.

        Parameters
        ----------
        retries : int
            429/timeout durumunda deneme sayisi. Toplu taramalarda 1 verilerek
            istek kotasi tuketilmemesi saglanir.

        Returns
        -------
        list | None
            [{"ad": str, "agirlik": float}, ...] veya None
        """
        fund_code = fund_code.upper().strip()

        slug = self._find_fund_slug(fund_code)
        if not slug:
            return None

        genel_url = f"https://www.kap.org.tr/tr/fon-bilgileri/genel/{slug}"

        response = None
        retries = max(int(retries), 1)
        for attempt in range(retries):
            try:
                response = requests.get(
                    genel_url + "?_rsc=1",
                    timeout=30,
                    headers={
                        "RSC": "1",
                        "Accept": "text/x-component",
                        "User-Agent": "Mozilla/5.0",
                    },
                )
                if response.status_code == 429:
                    if attempt + 1 < retries:
                        time.sleep(2 ** attempt + 1)
                        continue
                    return None
                response.raise_for_status()
                break
            except Exception as exc:
                logger.warning("KAP sayfasi alinamadi (%s): %s", fund_code, exc)
                response = None
                if attempt + 1 < retries:
                    time.sleep(1)

        if response is None or response.status_code != 200:
            logger.warning("KAP sayfasi alinamadi (%s)", fund_code)
            return None

        text = response.content.decode("utf-8", errors="replace")

        pairs = re.findall(
            r'"karsilastirmaOlcutu":"(.*?)","karsilastirmaOlcutununOrani":"(.*?)"',
            text,
        )

        if not pairs:
            return None

        raw = []
        for raw_name, raw_pct in pairs:
            name = raw_name.strip()
            try:
                weight = float(raw_pct.strip().replace(",", ".")) / 100.0
            except ValueError:
                weight = 1.0
            raw.append({"ad": name, "agirlik": weight})
        return raw

    def scrape_benchmark(self, fund_code: str) -> Optional[list]:
        """KAP sayfasından benchmark verilerini çeker.

        Parameters
        ----------
        fund_code : str
            TEFAS fon kodu (orn: "NJR")

        Returns
        -------
        list | None
            [{"kod": str, "agirlik": float, "ad": str}, ...] veya None
        """
        fund_code = fund_code.upper().strip()

        raw = self.fetch_raw_benchmarks(fund_code)
        if not raw:
            logger.warning("KAP sayfasinda benchmark verisi bulunamadi (%s)", fund_code)
            return None

        benchmarks = []
        by_code = {}

        for item in raw:
            name = item["ad"]
            code, source = resolve_benchmark_name(name)
            if not code:
                continue

            weight = item["agirlik"]
            if weight <= 0:
                # Acikca %0 verilen bilesen benchmark'a dahil degildir;
                # tam agirliga yukseltmek karisimi bozar.
                continue

            existing = by_code.get(code)
            if existing is not None:
                # Ayni koda cozulen satirlarin agirliklari toplanir; ilk
                # satirin adi/kaynagi korunur. Boylece goreli oran bozulmaz.
                existing["agirlik"] += weight
                continue

            entry = {
                "kod": code,
                "agirlik": weight,
                "ad": name,
                "eslesme": source,
            }
            by_code[code] = entry
            benchmarks.append(entry)

        if not benchmarks:
            logger.warning("KAP benchmarklari kodlara eslestirilemedi (%s)", fund_code)
            return None

        # Agirliklar toplami 0'dan buyukse normalize et (KAP verisi bozuksa)
        total = sum(b["agirlik"] for b in benchmarks)
        if total > 0 and abs(total - 1.0) > 0.01:
            for b in benchmarks:
                b["agirlik"] /= total

        logger.info("KAP'den benchmark bulundu (%s): %s adet", fund_code, len(benchmarks))
        self.save_cache(fund_code, benchmarks)
        return benchmarks
