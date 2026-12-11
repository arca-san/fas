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


def test_turkish_char_variants():
    # KAP bazen "Kâr Payı", "DİBS" yerine farkli yazimlar kullaniyor
    code, _ = resolve_benchmark_name("BIST-KYD 1 Aylık Kâr Payı (TL) Endeksi")
    assert code == "KARTL"
    code, _ = resolve_benchmark_name("BİST-KYD DİBS 91 Gün")
    assert code == "TD91G"


def test_bist_sector_index_falls_back_to_bist100():
    code, source = resolve_benchmark_name("BIST Banka Getiri Endeksi")
    assert code == "XU100.IS"
    assert source == "keyword"


def test_percentage_prefix_stripped():
    code, _ = resolve_benchmark_name("%90 BIST Katılım 100 Getiri Endeksi")
    assert code == "XU100.IS"


def test_legal_text_has_no_substitute():
    code, _ = resolve_benchmark_name("Fon serbest fon niteliğinde olduğu için uygulanmaz.")
    assert code is None


def test_audit_aliases():
    assert resolve_benchmark_name("BIST-KYD Özel Sektör Kira Sert. Endeksi")[0] == "KOZEL"
    assert resolve_benchmark_name("BİS 100 Getiri Endeksi")[0] == "XU100.IS"
    assert resolve_benchmark_name("Dynamic Food & Beverage Intellidex Getiri Endeksi (DZFTR)")[0] == "FHISE"


def test_bloomberg_and_foxberry():
    assert resolve_benchmark_name("Bloomberg Energy Subindex")[0] == "ATKAP"
    assert resolve_benchmark_name("Bloomberg Precious Metals Subindex")[0] == "ATKAP"
    assert resolve_benchmark_name("Bloomberg World Large&Mid Cap Price Return Index (WORLD Index)")[0] == "FHISE"
    assert resolve_benchmark_name("Foxberry Tematica Sustainable Future of Food NTR Index")[0] == "FHISE"


def test_final_audit_leftovers():
    assert resolve_benchmark_name("Ak Portföy Değer Odaklı 100 Getiri Endeksi")[0] == "XU100.IS"
    assert resolve_benchmark_name("Halkbank Sürdürülebilirlik 30 Getiri Endeksi")[0] == "XU030.IS"
    assert resolve_benchmark_name("Morningstar Global Artificial Intelligence Select Index (MSGAISNU Index)")[0] == "FHISE"
    assert resolve_benchmark_name("MVIS® Global Rare Earth/Strategic Metals Total Return Index (MVREMXTR)")[0] == "FHISE"
