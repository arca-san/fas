import numpy as np
import pandas as pd

from components.charts import benchmark_full_name, create_price_chart


def test_benchmark_full_name_known():
    assert benchmark_full_name("FHISE") == "BIST-KYD Hisse Senedi Fon"
    assert benchmark_full_name("MEVTL") == "BIST-KYD 1 Aylık Mevduat TL"


def test_benchmark_full_name_unknown_returns_code():
    assert benchmark_full_name("ZZZZ") == "ZZZZ"


def test_benchmark_hover_contains_full_name():
    dates = pd.date_range("2025-01-01", periods=30, freq="B")
    fund = pd.DataFrame({"tarih": dates, "fiyat": np.linspace(100, 110, 30)})
    bench = pd.Series(np.linspace(1000, 1050, 30), index=dates)

    fig = create_price_chart({"AAL": fund}, {"FHISE": bench})

    bench_trace = [t for t in fig.data if t.name == "FHISE"][0]
    assert "FHISE" in bench_trace.hovertemplate
    assert "BIST-KYD Hisse Senedi Fon" in bench_trace.hovertemplate


def _first_valid(values):
    return next(float(v) for v in values if not np.isnan(v))


def test_benchmark_rebased_to_common_window_start():
    """Benchmark fonun baslangicindan once basliyorsa ortak pencerede 0'a cekilmeli."""
    fund_dates = pd.date_range("2025-01-10", periods=10, freq="B")
    bench_dates = pd.date_range("2025-01-01", periods=30, freq="B")

    fund = pd.DataFrame({"tarih": fund_dates, "fiyat": np.linspace(100, 110, len(fund_dates))})
    bench = pd.Series(np.linspace(0.0, 10.0, len(bench_dates)), index=bench_dates)

    fig = create_price_chart({"AAL": fund}, {"FHISE": bench})

    fund_trace = [t for t in fig.data if t.name == "AAL"][0]
    bench_trace = [t for t in fig.data if t.name == "FHISE"][0]

    assert abs(_first_valid(fund_trace.y) - 0.0) < 1e-9
    assert abs(_first_valid(bench_trace.y) - 0.0) < 1e-9


def test_zero_based_benchmark_keeps_values():
    """Zaten 0 tabanli benchmark yeniden tabanlamada degismemeli."""
    fund_dates = pd.date_range("2025-01-10", periods=10, freq="B")
    fund = pd.DataFrame({"tarih": fund_dates, "fiyat": np.linspace(100, 110, len(fund_dates))})
    bench = pd.Series(np.linspace(0.0, 5.0, len(fund_dates)), index=fund_dates)

    fig = create_price_chart({"AAL": fund}, {"FHISE": bench})

    bench_trace = [t for t in fig.data if t.name == "FHISE"][0]
    np.testing.assert_allclose(
        np.asarray(bench_trace.y, dtype=float), bench.values, atol=1e-9
    )


def test_hover_shows_na_for_unmeasurable_metrics():
    """Olculemeyen metrikler hover'da 'N/A' olmali, 0,000 gibi gorunmemeli."""
    from config.constants import METRIC_SHARPE, METRIC_VOLATILITY

    dates = pd.date_range("2025-01-01", periods=30, freq="B")
    fund = pd.DataFrame({"tarih": dates, "fiyat": np.linspace(100, 110, 30)})
    metrics = {"AAL": {METRIC_SHARPE: None, METRIC_VOLATILITY: 12.5}}

    fig = create_price_chart({"AAL": fund}, {}, metrics=metrics)

    fund_trace = [t for t in fig.data if t.name == "AAL"][0]
    assert "Sharpe: N/A" in fund_trace.hovertemplate
    assert "Volatilite: 12.50%" in fund_trace.hovertemplate


def test_mix_benchmark_rebased_to_common_window_start():
    """Karma kiyas serisi de ortak pencerenin basinda 0'a cekilmeli."""
    fund_dates = pd.date_range("2025-01-10", periods=10, freq="B")
    mix_dates = pd.date_range("2025-01-01", periods=30, freq="B")

    fund = pd.DataFrame({"tarih": fund_dates, "fiyat": np.linspace(100, 110, len(fund_dates))})
    mix = pd.Series(np.linspace(0.0, 8.0, len(mix_dates)), index=mix_dates)

    fig = create_price_chart(
        {"AAL": fund}, mix_benchmark={"series": mix, "name": "Karma"}
    )

    mix_trace = [t for t in fig.data if t.name == "Karma"][0]
    assert abs(_first_valid(mix_trace.y) - 0.0) < 1e-9
