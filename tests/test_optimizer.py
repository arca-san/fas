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
import pytest

from components.optimizer import (
    compute_daily_returns,
    compute_expected_returns,
    goal_based_projection,
    monte_carlo_stats,
    simulate_rebalancing,
)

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

# ── compute_expected_returns pozitif olmayan büyüme regresyon testleri ──

def test_compute_expected_returns_non_positive_growth_is_finite(monkeypatch):
    """Kümülatif büyüme <= 0 iken sonuç sonlu 0.0 olmalı, NaN değil.

    Fiyat serisinden -%100'ün altında bir getiri üretilemez (pct_change > -1);
    bu yüzden compute_daily_returns'ü negatif taban üreten bir seriyle değiştir.
    Kesirli üs negatif tabanda NaN üretir ve bu NaN optimizasyon girdilerine
    (max_sharpe_portfolio, efficient_frontier_points) sızardı.
    """
    import components.optimizer as optimizer

    dates = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"])
    # Kümülatif büyüme: 0.9 * 1.0 * -0.5 = -0.45 (< 0); -1.5 getirisi
    # (1 + r) çarpanını negatif yapar.
    daily = pd.Series([-0.1, 0.0, -1.5], index=dates)
    monkeypatch.setattr(optimizer, "compute_daily_returns", lambda _fd: {"AAA": daily})

    result, kodlar = compute_expected_returns({"AAA": _fund_df(dates, [1.0, 2.0, 3.0])})

    assert kodlar == ["AAA"]
    assert np.isfinite(result).all()
    assert result[0] == 0.0


def test_compute_expected_returns_non_finite_growth_is_finite():
    """Sonsuz fiyat sonsuz büyüme üretir; sonuç inf değil 0.0 olmalı."""
    dates = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"])
    df = _fund_df(dates, [100.0, np.inf, 100.0])

    result, kodlar = compute_expected_returns({"AAA": df})

    assert kodlar == ["AAA"]
    assert np.isfinite(result).all()
    assert result[0] == 0.0


def test_compute_expected_returns_normal_case_unchanged():
    """Büyüme > 0 iken değer, growth ** (252/n) - 1 formülüyle birebir aynı."""
    dates = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"])
    funds = {
        "A": _fund_df(dates, [100.0, 110.0, 121.0, 133.1]),
        "B": _fund_df(dates, [100.0, 95.0, 90.25, 85.7375]),
    }
    result, kodlar = compute_expected_returns(funds)

    daily = compute_daily_returns(funds)
    expected = [
        float((1 + daily[k]).prod()) ** (252 / len(daily[k])) - 1 for k in kodlar
    ]
    np.testing.assert_allclose(result, expected, rtol=0, atol=0)


# ── goal_based_projection hedef katkısı regresyon testleri ──────────────

def _annuity_inputs(annual_return=0.12):
    """Tek varlıklı, deterministik girdi: aylık getiri (1+r)^(1/12)-1."""
    returns = np.array([annual_return])
    cov = np.array([[0.0]])
    weights = np.array([1.0])
    return returns, cov, weights

def _replay(initial, aylik_katki, years, aylik_ret):
    """Bileşik aylık döngüyü yeniden oynatır (projeksiyon döngüsüyle aynı)."""
    nominal = initial
    for _ in range(years * 12):
        nominal = nominal * (1 + aylik_ret) + aylik_katki
    return nominal

def test_goal_based_projection_contribution_reaches_target():
    """Dönen aylık katkı, mevcut döngüyle hedefe 0.01 TL / 1e-6 rel. ulaşmalı."""
    annual_return, initial, years, target = 0.12, 100_000.0, 10, 500_000.0
    returns, cov, weights = _annuity_inputs(annual_return)

    result = goal_based_projection(
        returns, cov, weights, initial=initial, years=years, target=target,
    )

    aylik_ret = (1 + annual_return) ** (1 / 12) - 1
    # aylik_gerekli kuruşa yuvarlandığı için 120 ayda biriken sapma göreli ölçülür.
    final = _replay(initial, result["aylik_gerekli"], years, aylik_ret)
    assert final == pytest.approx(target, rel=1e-6)

def test_goal_based_projection_zero_return_limit():
    """a == 0 limitinde katkı (hedef - başlangıç) / (years*12) olmalı."""
    returns = np.array([0.0])
    cov = np.array([[0.0]])
    weights = np.array([1.0])
    initial, years, target = 120_000.0, 5, 240_000.0

    result = goal_based_projection(
        returns, cov, weights, initial=initial, years=years, target=target,
    )

    n = years * 12
    expected_katki = (target - initial) / n
    assert result["aylik_gerekli"] == pytest.approx(expected_katki, abs=0.01)
    assert _replay(initial, expected_katki, years, 0.0) == pytest.approx(target, abs=0.01)

def test_goal_based_projection_target_already_met():
    """Başlangıç bakiyesinin büyümesi hedefe yetiyorsa katkı 0.0 ve negatif değil."""
    annual_return, initial, years, target = 0.12, 100_000.0, 10, 150_000.0
    returns, cov, weights = _annuity_inputs(annual_return)

    result = goal_based_projection(
        returns, cov, weights, initial=initial, years=years, target=target,
    )

    aylik_ret = (1 + annual_return) ** (1 / 12) - 1
    assert _replay(initial, 0.0, years, aylik_ret) >= target
    assert result["aylik_gerekli"] == 0.0

def test_goal_based_projection_without_target_returns_none():
    """target verilmezse aylik_gerekli, monthly_add'i yankılamadan None dönmeli."""
    returns, cov, weights = _annuity_inputs()

    result = goal_based_projection(returns, cov, weights, monthly_add=1000.0)

    assert result["aylik_gerekli"] is None
    assert set(result) == {"nominal_son", "reel_son", "aylik_gerekli", "projeksiyon"}

def test_goal_based_projection_preserves_projection_outputs():
    """target, nominal_son / reel_son / projeksiyon değerlerini değiştirmemeli."""
    returns, cov, weights = _annuity_inputs()
    kwargs = dict(initial=100_000.0, monthly_add=1000.0, years=3, inflation=0.20)

    without_target = goal_based_projection(returns, cov, weights, **kwargs)
    with_target = goal_based_projection(returns, cov, weights, target=400_000.0, **kwargs)

    assert with_target["nominal_son"] == without_target["nominal_son"]
    assert with_target["reel_son"] == without_target["reel_son"]
    assert with_target["projeksiyon"] == without_target["projeksiyon"]

# ── simulate_rebalancing bileşik değer regresyon testleri ───────────────

def _two_fund_prices():
    """Ortak tarihli iki fon: A hızla artar, B düşer."""
    dates = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"])
    a = _fund_df(dates, [100.0, 110.0, 121.0, 133.1])
    b = _fund_df(dates, [100.0, 95.0, 90.25, 85.7375])
    return {"A": a, "B": b}, dates

def test_simulate_rebalancing_compounds_value():
    """Son değer, günlük ağırlıklı brüt getirilerin bileşik çarpımına eşit olmalı."""
    funds, dates = _two_fund_prices()
    weights = {"A": 0.6, "B": 0.4}
    # Aynı yıl içinde 'yearly' frekans ve threshold=0 → hiç rebalans yok.
    result = simulate_rebalancing(funds, weights, rebalance_freq="yearly", threshold=0.0)

    expected = 1.0
    w = np.array([0.6, 0.4])
    for i in range(1, len(dates)):
        pa, pb = funds["A"]["fiyat"], funds["B"]["fiyat"]
        ra = pa.iloc[i] / pa.iloc[i - 1] - 1
        rb = pb.iloc[i] / pb.iloc[i - 1] - 1
        gross = w[0] * (1 + ra) + w[1] * (1 + rb)
        expected *= gross
        w = w * np.array([1 + ra, 1 + rb]) / gross

    assert result["portfoy_deger"].iloc[-1] == pytest.approx(expected, rel=1e-12)

def test_simulate_rebalancing_cost_reduces_final_value():
    """Her gün rebalans: maliyet toplamı > 0 ve nihai değer maliyetsizden düşük."""
    funds, _ = _two_fund_prices()
    weights = {"A": 0.6, "B": 0.4}
    with_cost = simulate_rebalancing(funds, weights, rebalance_freq="daily",
                                     threshold=0.0, cost_bps=50.0)
    no_cost = simulate_rebalancing(funds, weights, rebalance_freq="daily",
                                   threshold=0.0, cost_bps=0.0)

    assert with_cost["islem_maliyeti"].sum() > 0
    # Maliyet her gün bileşik değerden düşülür: nihai değer, maliyetsiz değerin
    # (1 - maliyet) çarpımına tam eşit olmalı; tek günlük bir çarpandan farklı olarak.
    expected = no_cost["portfoy_deger"].iloc[-1] * np.prod(1 - with_cost["islem_maliyeti"].to_numpy())
    assert with_cost["portfoy_deger"].iloc[-1] == pytest.approx(expected, rel=1e-12)
    assert with_cost["portfoy_deger"].iloc[-1] < no_cost["portfoy_deger"].iloc[-1]

def test_simulate_rebalancing_zero_weights_returns_empty():
    """Tüm ağırlıklar sıfır: sıfıra bölme yerine boş DataFrame dönmeli."""
    funds, _ = _two_fund_prices()
    result = simulate_rebalancing(funds, {"A": 0.0, "B": 0.0})

    assert result.empty
    assert not result.isna().any().any()

def test_simulate_rebalancing_duplicate_dates_are_deduped():
    """Aynı tarih iki kez: .loc[dt] Series döndürüp patlamamalı; son satır geçerli."""
    dates = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-03", "2024-01-04", "2024-01-05"])
    tekrarli = _fund_df(dates, [100.0, 101.0, 102.0, 103.0, 104.0])
    # Tekilleştirilmiş karşılığı: 2024-01-03 için son satır (102.0) kalır.
    tek = _fund_df(
        pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"]),
        [100.0, 102.0, 103.0, 104.0],
    )

    tekrarli_sonuc = simulate_rebalancing({"A": tekrarli}, {"A": 1.0},
                                         rebalance_freq="yearly", threshold=0.0)
    tek_sonuc = simulate_rebalancing({"A": tek}, {"A": 1.0},
                                     rebalance_freq="yearly", threshold=0.0)

    pd.testing.assert_frame_equal(tekrarli_sonuc, tek_sonuc)

def test_simulate_rebalancing_empty_fund_dict_returns_empty():
    """Boş sözlük: IndexError yerine boş DataFrame dönmeli."""
    result = simulate_rebalancing({}, {})

    assert result.empty

def test_simulate_rebalancing_skips_invalid_frames_and_prices():
    """Eksik sütunlu girdi yok sayılır; geçersiz fiyatlı tarih ortak eksenden düşer."""
    funds, dates = _two_fund_prices()
    funds["EKSIK"] = pd.DataFrame({"tarih": dates})  # "fiyat" yok
    funds["NAN"] = _fund_df(dates, [100.0, np.nan, 100.0, 100.0])
    funds["SIFIR"] = _fund_df(dates, [100.0, 0.0, 100.0, 100.0])

    sonuc = simulate_rebalancing(funds, {"A": 0.5, "B": 0.5},
                                 rebalance_freq="yearly", threshold=0.0)

    # NAN/SIFIR fonlarının 2. tarihi geçersiz: ortak eksen o günü içermez.
    gecerli = dates[[0, 2, 3]]
    assert list(sonuc["tarih"]) == list(gecerli)

    beklenen = simulate_rebalancing(
        {
            "A": funds["A"][funds["A"]["tarih"].isin(gecerli)],
            "B": funds["B"][funds["B"]["tarih"].isin(gecerli)],
        },
        {"A": 0.5, "B": 0.5}, rebalance_freq="yearly", threshold=0.0,
    )
    pd.testing.assert_frame_equal(sonuc, beklenen)
    assert np.isfinite(sonuc["portfoy_deger"]).all()

def test_simulate_rebalancing_monotonic_prices_monotonic_value():
    """Sürekli artan fiyatlar: portföy değeri kesin artmalı."""
    dates = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"])
    funds = {
        "A": _fund_df(dates, [100.0, 101.0, 103.0, 106.0]),
        "B": _fund_df(dates, [100.0, 102.0, 105.0, 109.0]),
    }
    result = simulate_rebalancing(funds, {"A": 0.5, "B": 0.5},
                                  rebalance_freq="monthly", threshold=0.0)

    values = result["portfoy_deger"].to_numpy()
    assert np.all(np.diff(values) > 0)

    # Aynı ay içinde rebalans yok: değer, günlük ağırlıklı brüt getirilerin bileşikidir.
    expected = 1.0
    w = np.array([0.5, 0.5])
    pa, pb = funds["A"]["fiyat"], funds["B"]["fiyat"]
    for i in range(1, len(dates)):
        ra, rb = pa.iloc[i] / pa.iloc[i - 1] - 1, pb.iloc[i] / pb.iloc[i - 1] - 1
        gross = w[0] * (1 + ra) + w[1] * (1 + rb)
        expected *= gross
        w = w * np.array([1 + ra, 1 + rb]) / gross
    assert values[-1] == pytest.approx(expected, rel=1e-12)


# ── monte_carlo_stats VaR/CVaR işaret regresyon testleri ───────────────

def test_monte_carlo_stats_no_loss_reports_zero_var():
    """Tüm terminal değerler başlangıcın üzerindeyse VaR/CVaR 0 olmalı.

    Eski ``abs(terminal - initial)`` uygulaması, hiç kayıp olmadığı halde
    tam sermaye kaybı (100000) gösteriyordu.
    """
    terminal = np.full(5000, 200_000.0)
    stats = monte_carlo_stats(terminal, initial=100_000.0)

    assert stats["VaR (95%)"] == 0.0
    assert stats["CVaR (95%)"] == 0.0


def test_monte_carlo_stats_loss_reports_positive_loss():
    """Tüm terminal değerler başlangıcın altındaysa VaR/CVaR kaybı göstermeli."""
    terminal = np.full(5000, 50_000.0)
    stats = monte_carlo_stats(terminal, initial=100_000.0)

    assert stats["VaR (95%)"] == 50_000.0
    assert stats["CVaR (95%)"] == 50_000.0


def test_monte_carlo_stats_mixed_distribution_var_matches_percentile():
    """Karma dağılımda VaR, 5. persentil kaybıyla birebir aynı olmalı."""
    rng = np.random.default_rng(0)
    terminal = 100_000.0 * (1 + rng.normal(0.05, 0.20, 5000))
    stats = monte_carlo_stats(terminal, initial=100_000.0)

    p5 = np.percentile(terminal, 5)
    tail = terminal[terminal <= p5]
    assert stats["VaR (95%)"] == pytest.approx(max(0.0, 100_000.0 - p5), abs=0.01)
    assert stats["CVaR (95%)"] == pytest.approx(max(0.0, 100_000.0 - tail.mean()), abs=0.01)
