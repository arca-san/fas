import json
from unittest.mock import patch, MagicMock

import pytest

from scraper.kap_scraper import KAPScraper


FUND_LIST_HTML = '''
<html><body>
<a href="/tr/fon-bilgileri/ozet/njr-nurol-portfoy-birinci-borclanma-araclari-fonu">NJR</a>
</body></html>
'''

RSC_PAYLOAD = '''
"x":"y","karsilastirmaOlcutu":"BIST-KYD DİBS 182 Gün Endeksi","karsilastirmaOlcutununOrani":"40"
"x":"y","karsilastirmaOlcutu":"BIST-KYD ÖSBA Sabit Endeksi ","karsilastirmaOlcutununOrani":"40"
"x":"y","karsilastirmaOlcutu":"BIST-KYD ÖSBA Değişken Endeksi","karsilastirmaOlcutununOrani":"10"
"x":"y","karsilastirmaOlcutu":"BIST-KYD 1 Aylık Mevduat TL Endeksi","karsilastirmaOlcutununOrani":"10"
'''


def _mock_response(text, status_code=200):
    response = MagicMock()
    response.status_code = status_code
    response.content = text.encode("utf-8")
    response.text = text
    response.raise_for_status = MagicMock()
    if status_code >= 400:
        from requests.exceptions import HTTPError
        response.raise_for_status.side_effect = HTTPError(f"{status_code} Error")
    return response


def test_scrape_benchmark_parses_njr():
    import scraper.kap_scraper as kap_mod
    kap_mod._FUND_LIST_HTML = None
    scraper = KAPScraper(cache_file="/tmp/scratchpad/test_benchmarks.json")
    # ensure clean cache
    try:
        import os
        os.remove("/tmp/scratchpad/test_benchmarks.json")
    except FileNotFoundError:
        pass

    responses = [
        _mock_response(FUND_LIST_HTML),
        _mock_response(RSC_PAYLOAD),
    ]

    with patch("scraper.kap_scraper.requests.get", side_effect=responses):
        result = scraper.scrape_benchmark("NJR")

    assert result is not None
    assert len(result) == 4
    codes = [item["kod"] for item in result]
    assert "T182G" in codes
    assert "OSABT" in codes
    assert "ODEGS" in codes
    assert "MEVTL" in codes
    weights = {item["kod"]: item["agirlik"] for item in result}
    assert abs(weights["T182G"] - 0.4) < 1e-9
    assert abs(weights["OSABT"] - 0.4) < 1e-9


def _scrape_with_raw(raw, tmp_path, fund_code="NJR"):
    """fetch_raw_benchmarks mock'lanmis sekilde scrape_benchmark calistir."""
    scraper = KAPScraper(cache_file=tmp_path / "benchmarks.json")
    with patch.object(KAPScraper, "fetch_raw_benchmarks", return_value=raw):
        return scraper.scrape_benchmark(fund_code)


def test_duplicate_codes_keep_relative_ratio(tmp_path):
    # Iki satir ayni koda cozulurse agirliklar toplanmali: 40/30/30 -> 70/30,
    # 57/43 degil. Toplam 1.0 oldugu icin yeniden normalize edilmez.
    raw = [
        {"ad": "BIST-KYD DİBS 182 Gün Endeksi", "agirlik": 0.4},
        {"ad": "Kamu İç Borçlanma 182 Gün", "agirlik": 0.3},
        {"ad": "BIST 100 Getiri Endeksi", "agirlik": 0.3},
    ]

    result = _scrape_with_raw(raw, tmp_path)

    assert result is not None
    weights = {item["kod"]: item["agirlik"] for item in result}
    assert set(weights) == {"T182G", "XU100.IS"}
    assert abs(weights["T182G"] - 0.7) < 1e-9
    assert abs(weights["XU100.IS"] - 0.3) < 1e-9
    assert abs(sum(weights.values()) - 1.0) < 1e-9
    # Ilk satirin adi korunur.
    entry = next(item for item in result if item["kod"] == "T182G")
    assert entry["ad"] == "BIST-KYD DİBS 182 Gün Endeksi"


def test_duplicate_codes_relative_ratio_not_renormalized(tmp_path):
    # Toplam 1.0'dan uzaksa yalnizca toplam uzerinden normalize edilir;
    # goreli oran (70/30) korunur.
    raw = [
        {"ad": "BIST-KYD DİBS 182 Gün Endeksi", "agirlik": 0.4},
        {"ad": "Kamu İç Borçlanma 182 Gün", "agirlik": 0.3},
        {"ad": "BIST 100 Getiri Endeksi", "agirlik": 0.3},
        {"ad": "BIST-KYD ÖSBA Sabit Endeksi", "agirlik": 0.4},
    ]

    result = _scrape_with_raw(raw, tmp_path)

    weights = {item["kod"]: item["agirlik"] for item in result}
    assert abs(sum(weights.values()) - 1.0) < 1e-9
    ratio = weights["T182G"] / weights["XU100.IS"]
    assert abs(ratio - 0.7 / 0.3) < 1e-9


def test_zero_weight_row_is_excluded(tmp_path):
    raw = [
        {"ad": "BIST-KYD DİBS 182 Gün Endeksi", "agirlik": 0.0},
        {"ad": "BIST 100 Getiri Endeksi", "agirlik": 0.6},
        {"ad": "BIST-KYD ÖSBA Sabit Endeksi", "agirlik": 0.4},
    ]

    result = _scrape_with_raw(raw, tmp_path)

    assert result is not None
    codes = [item["kod"] for item in result]
    assert "T182G" not in codes
    weights = {item["kod"]: item["agirlik"] for item in result}
    assert abs(weights["XU100.IS"] - 0.6) < 1e-9
    assert abs(weights["OSABT"] - 0.4) < 1e-9


def test_zero_weight_does_not_inflate_others(tmp_path):
    # 0 agirlikli satir tam agirliga yukseltilmemeli: 0.5 + 1.0 = 1.5 -> 33/67
    # yerine 0.5/0.5 -> 50/50 kalir.
    raw = [
        {"ad": "BIST-KYD DİBS 182 Gün Endeksi", "agirlik": 0.0},
        {"ad": "BIST 100 Getiri Endeksi", "agirlik": 0.5},
        {"ad": "BIST-KYD ÖSBA Sabit Endeksi", "agirlik": 0.5},
    ]

    result = _scrape_with_raw(raw, tmp_path)

    weights = {item["kod"]: item["agirlik"] for item in result}
    assert set(weights) == {"XU100.IS", "OSABT"}
    assert abs(weights["XU100.IS"] - 0.5) < 1e-9
    assert abs(weights["OSABT"] - 0.5) < 1e-9


def test_all_zero_weights_returns_none(tmp_path):
    raw = [{"ad": "BIST 100 Getiri Endeksi", "agirlik": 0.0}]

    assert _scrape_with_raw(raw, tmp_path) is None


def test_distinct_codes_sum_to_one(tmp_path):
    raw = [
        {"ad": "BIST-KYD DİBS 182 Gün Endeksi", "agirlik": 0.5},
        {"ad": "BIST 100 Getiri Endeksi", "agirlik": 0.3},
        {"ad": "BIST-KYD ÖSBA Sabit Endeksi", "agirlik": 0.1},
    ]

    result = _scrape_with_raw(raw, tmp_path)

    assert result is not None
    assert len(result) == 3
    assert abs(sum(item["agirlik"] for item in result) - 1.0) < 1e-9


def test_get_cached_returns_saved_data():
    cache_path = "/tmp/scratchpad/test_benchmarks2.json"
    try:
        import os
        os.remove(cache_path)
    except FileNotFoundError:
        pass

    scraper = KAPScraper(cache_file=cache_path)
    data = [{"kod": "T182G", "agirlik": 0.4, "ad": "x"}]
    scraper.save_cache("NJR", data)

    cached = scraper.get_cached("NJR")
    assert cached == data
