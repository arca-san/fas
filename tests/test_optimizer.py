# -*- coding: utf-8 -*-
"""compute_daily_returns tarih hizalama regresyon testleri.

Eski uygulama getirileri pozisyonel olarak ``tarihler[-len(ret):]`` ile
etiketliyordu; içeride atılan bir satır (NaN/sıfır fiyat) sonraki tüm
getirileri yanlış tarihlere bağlıyordu. Bu testler getirinin gerçek tarihiyle
etiketlendiğini, tarih tekrarlarının tekilleştirildiğini ve sıfır fiyatın
inf/NaN getiri üretmediğini doğrular.
"""

import numpy as np
import pandas as pd

from components.optimizer import compute_daily_returns

DATES = pd.to_datetime([
    "2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05", "2024-01-08",
])


def _fund_df(dates, prices):
    return pd.DataFrame({"tarih": dates, "fiyat": prices})


def test_interior_nan_price_keeps_true_dates():
    """3. fiyat NaN: getiriler sonraki tarihlere kaymamalı."""
    prices = [100.0, 110.0, np.nan, 121.0, 133.1]
    result = compute_daily_returns({"AAA": _fund_df(DATES, prices)})

    ret = result["AAA"]
    # NaN satırı atılır; kalan bitişik çiftler d2-d1, d4-d2, d5-d4.
    expected_index = pd.DatetimeIndex([DATES[1], DATES[3], DATES[4]])
    pd.testing.assert_index_equal(ret.index, expected_index)

    expected = pd.Series(
        [110.0 / 100.0 - 1, 121.0 / 110.0 - 1, 133.1 / 121.0 - 1],
        index=expected_index,
        name="fiyat",
    )
    pd.testing.assert_series_equal(ret, expected)


def test_duplicate_dates_yield_unique_index():
    """Aynı gün iki satır: sonuncusu geçerli, index tekrarsız olmalı."""
    dates = [DATES[0], DATES[0], DATES[1], DATES[2]]
    prices = [1.0, 2.0, 3.0, 4.0]
    result = compute_daily_returns({"AAA": _fund_df(dates, prices)})

    ret = result["AAA"]
    assert not ret.index.has_duplicates
    pd.testing.assert_index_equal(ret.index, pd.DatetimeIndex([DATES[1], DATES[2]]))
    # d1 için son satır (2.0) geçerli: d2 getirisi 3.0/2.0 - 1.
    assert ret.iloc[0] == 3.0 / 2.0 - 1
    assert ret.iloc[1] == 4.0 / 3.0 - 1


def test_zero_price_produces_no_inf():
    """Sıfır fiyat atılır: inf/NaN getiri dönmemeli."""
    prices = [100.0, 0.0, 102.0, 103.0]
    result = compute_daily_returns({"AAA": _fund_df(DATES[:4], prices)})

    ret = result["AAA"]
    assert np.isfinite(ret).all()
    pd.testing.assert_index_equal(ret.index, pd.DatetimeIndex([DATES[2], DATES[3]]))
    assert ret.iloc[0] == 102.0 / 100.0 - 1
    assert ret.iloc[1] == 103.0 / 102.0 - 1


def test_fund_with_less_than_two_returns_absent():
    """Yetersiz geçerli getiri üreten fon sonuç sözlüğüne girmemeli."""
    result = compute_daily_returns({
        "TEK": _fund_df(DATES[:2], [100.0, 101.0]),
        "BOS": pd.DataFrame(),
        "NAN": _fund_df(DATES, [np.nan] * 5),
    })
    assert result == {}


def test_sorted_input_not_required():
    """Sırasız girdi de tarihe göre doğru sıralanmalı."""
    dates = [DATES[2], DATES[0], DATES[1]]
    prices = [4.0, 1.0, 2.0]
    result = compute_daily_returns({"AAA": _fund_df(dates, prices)})

    ret = result["AAA"]
    pd.testing.assert_index_equal(ret.index, pd.DatetimeIndex([DATES[1], DATES[2]]))
    assert ret.iloc[0] == 2.0 / 1.0 - 1
    assert ret.iloc[1] == 4.0 / 2.0 - 1
