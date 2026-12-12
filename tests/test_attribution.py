# -*- coding: utf-8 -*-
"""find_similar_funds regresyon testleri (tarih hizalama)."""

import numpy as np
import pandas as pd

from components.attribution import find_similar_funds


def _fund_df(dates, prices):
    return pd.DataFrame({"tarih": dates, "fiyat": prices})


def _price_series(n, seed):
    rng = np.random.default_rng(seed)
    rets = rng.normal(0, 0.01, n)
    return 100 * np.exp(np.cumsum(rets))


def test_find_similar_funds_aligns_by_date():
    dates = pd.date_range("2024-01-01", periods=80, freq="B")
    prices = _price_series(80, 11)

    # Aynı getiri serisi, 5 iş günü kaydırılmış: pozisyonel korelasyon ~1.0,
    # tarih hizalı korelasyon ~0.
    fund_a = _fund_df(dates, prices)
    fund_b = _fund_df(dates + pd.offsets.BDay(5), prices)

    result = find_similar_funds("A", {"A": fund_a, "B": fund_b})

    scores = {item["kod"]: item["skor"] for item in result}
    assert scores["B"] < 0.2
    assert all(not np.isnan(item["skor"]) for item in result)


def test_find_similar_funds_excludes_few_common_dates():
    dates = pd.date_range("2024-01-01", periods=80, freq="B")
    fund_a = _fund_df(dates, _price_series(80, 1))

    # Ortak tarih sayısı 20'nin altında → elenir
    fund_short = _fund_df(dates[:10], _price_series(10, 2))

    result = find_similar_funds("A", {"A": fund_a, "SHORT": fund_short})

    assert [item["kod"] for item in result] == []


def test_find_similar_funds_skips_nan_correlation():
    dates = pd.date_range("2024-01-01", periods=40, freq="B")
    fund_a = _fund_df(dates, _price_series(40, 3))

    # Sabit fiyat → getiri hep 0 → korelasyon tanımsız (NaN)
    fund_flat = _fund_df(dates, np.full(40, 100.0))

    result = find_similar_funds("A", {"A": fund_a, "FLAT": fund_flat})

    assert [item["kod"] for item in result] == []


def test_find_similar_funds_keeps_shape_and_top_n():
    dates = pd.date_range("2024-01-01", periods=60, freq="B")
    fund_dict = {"A": _fund_df(dates, _price_series(60, 5))}
    for i in range(5):
        fund_dict[f"F{i}"] = _fund_df(dates, _price_series(60, 100 + i))

    result = find_similar_funds("A", fund_dict, top_n=3)

    assert len(result) == 3
    assert all(set(item) == {"kod", "skor"} for item in result)
    assert [item["skor"] for item in result] == sorted(
        [item["skor"] for item in result], reverse=True
    )
