from scraper.kap_scraper import resolve_benchmark_name


def test_exact_name():
    code, source = resolve_benchmark_name("BIST-KYD Hisse Senedi Fon Endeksi")
    assert code == "FHISE"
    assert source == "exact"


def test_alias_bist100():
    code, source = resolve_benchmark_name("BIST 100 Getiri Endeksi")
    assert code == "XU100.IS"
    assert source == "alias"


def test_alias_repo_variant():
    code, source = resolve_benchmark_name("BIST-KYD Repo (Brüt)Endeksi")
    assert code == "REPBR"
    assert source in ("exact", "alias")


def test_keyword_fallback():
    code, source = resolve_benchmark_name("BIST-KYD DİBS 91 Gün Endeksi")
    assert code == "TD91G"
    assert source in ("exact", "alias", "keyword")


def test_unknown_name():
    code, source = resolve_benchmark_name("Bilinmeyen Bir Endeks")
    assert code is None
    assert source is None
