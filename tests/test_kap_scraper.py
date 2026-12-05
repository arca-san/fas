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
