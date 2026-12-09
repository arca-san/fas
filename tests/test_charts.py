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
