import math
import warnings

import numpy as np
import pandas as pd
import pytest

from components.metrics import (
    calculate_fund_metrics,
    calculate_mix_metrics,
    _annual_return,
    _annualized_vol,
    _downside_vol,
    _max_drawdown,
    _value_at_risk,
    _conditional_var,
    _r_squared,
    benchmark_correlation,
    get_fund_benchmarks,
)
from config.settings import VAR_CONFIDENCE
from config.constants import (
    METRIC_SHARPE,
    METRIC_SORTINO,
    METRIC_TOTAL_RETURN,
    METRIC_ANNUALIZED_RETURN,
    METRIC_VOLATILITY,
    METRIC_MAX_DRAWDOWN,
    METRIC_VAR,
    METRIC_CVAR,
    METRIC_BETA,
    METRIC_ALPHA,
    METRIC_INFORMATION_RATIO,
    METRIC_TREYNOR,
    METRIC_R_SQUARED,
)


class TestAnnualReturn:
    def test_zero_returns(self):
        assert _annual_return(pd.Series([])) == 0.0

    def test_constant_returns(self):
        r = pd.Series([0.0] * 10)
        assert _annual_return(r) == 0.0

    def test_positive_return(self):
        r = pd.Series([0.001] * 252)
        result = _annual_return(r)
        assert result > 0

    def test_single_value(self):
        r = pd.Series([0.01])
        result = _annual_return(r)
        expected = (1.01) ** 252 - 1
        assert abs(result - expected) < 1e-6


class TestAnnualizedVol:
    def test_zero_std(self):
        r = pd.Series([0.0] * 10)
        assert _annualized_vol(r) == 0.0

    def test_known_vol(self):
        r = pd.Series([0.01] * 252)
        assert _annualized_vol(r) == 0.0

    def test_random_vol(self):
        np.random.seed(0)
        r = pd.Series(np.random.normal(0, 0.01, 252))
        result = _annualized_vol(r)
        assert result > 0
        assert result * 100 < 50


class TestDownsideVol:
    def test_no_negative(self):
        r = pd.Series([0.01, 0.02, 0.03])
        assert _downside_vol(r) == 0.0

    def test_with_negatives(self):
        r = pd.Series([-0.01, 0.02, -0.02, 0.01])
        result = _downside_vol(r)
        assert result > 0

    def test_empty(self):
        assert _downside_vol(pd.Series([])) == 0.0


class TestMaxDrawdown:
    def test_increasing(self):
        r = pd.Series([0.01] * 100)
        assert _max_drawdown(r) == 0.0

    def test_single_drop(self):
        r = pd.Series([0.0, 0.0, -0.5, 0.1])
        # Cumulative: 1, 1, 0.5, 0.55 => max dd = (0.5 - 1) / 1 = 0.5 = 50%
        result = _max_drawdown(r)
        assert abs(result - 50.0) < 0.01

    def test_no_drawdown(self):
        r = pd.Series([0.05, 0.03, 0.02])
        result = _max_drawdown(r)
        assert result >= 0

    def test_short_series(self):
        assert _max_drawdown(pd.Series([0.01])) == 0.0

    def test_first_return_negative_counts_initial_capital(self):
        # Ilk getiri negatifse baslangic sermayesi (1.0) zirve olarak
        # alinmali: 1 -> 0.5 => %50 dusus.
        assert abs(_max_drawdown(pd.Series([-0.50])) - 50.0) < 0.01
        assert abs(_max_drawdown(pd.Series([-0.5, 0.1])) - 50.0) < 0.01

    def test_empty_series(self):
        assert _max_drawdown(pd.Series([], dtype=float)) == 0.0


class TestValueAtRisk:
    def test_known_distribution(self):
        np.random.seed(0)
        r = pd.Series(np.random.normal(0, 0.02, 1000))
        result = _value_at_risk(r)
        assert result > 0

    def test_short_series(self):
        assert _value_at_risk(pd.Series([0.01])) == 0.0

    def test_no_losses_returns_zero(self):
        # Tamamen pozitif getirili seride "kayip" olmadigi icin 0.0 doner.
        r = pd.Series([0.001, 0.002, 0.003, 0.004, 0.005] * 4)
        assert _value_at_risk(r) == 0.0

    def test_mixed_series_unchanged(self):
        r = pd.Series([-0.03, -0.01, 0.0, 0.01, 0.02, 0.03, -0.02, 0.015])
        p5 = np.percentile(r, (1 - VAR_CONFIDENCE) * 100)
        assert abs(_value_at_risk(r) - max(0.0, -p5) * 100) < 1e-12


class TestConditionalVar:
    def test_known_distribution(self):
        np.random.seed(0)
        r = pd.Series(np.random.normal(0, 0.02, 1000))
        result = _conditional_var(r)
        assert result > 0
        assert result > _value_at_risk(r)

    def test_short_series(self):
        assert _conditional_var(pd.Series([0.01])) == 0.0

    def test_no_losses_returns_zero(self):
        r = pd.Series([0.001, 0.002, 0.003, 0.004, 0.005] * 4)
        assert _conditional_var(r) == 0.0

    def test_mixed_series_unchanged(self):
        r = pd.Series([-0.03, -0.01, 0.0, 0.01, 0.02, 0.03, -0.02, 0.015])
        threshold = np.percentile(r, (1 - VAR_CONFIDENCE) * 100)
        tail = r[r <= threshold]
        assert abs(_conditional_var(r) - max(0.0, -tail.mean()) * 100) < 1e-12


class TestRSquared:
    def test_perfect_correlation(self):
        np.random.seed(0)
        x = pd.Series(np.random.normal(0, 0.01, 100))
        y = x * 2
        result = _r_squared(x, y)
        assert abs(result - 1.0) < 0.01

    def test_no_correlation(self):
        np.random.seed(0)
        x = pd.Series(np.random.normal(0, 0.01, 100))
        y = pd.Series(np.random.normal(0, 0.01, 100))
        result = _r_squared(x, y)
        assert result is not None
        assert 0 <= result <= 0.3

    def test_insufficient_data(self):
        x = pd.Series([0.01, 0.02])
        y = pd.Series([0.03, 0.04])
        assert _r_squared(x, y) is None

    def test_empty_intersection(self):
        x = pd.Series([0.01, 0.02], index=[1, 2])
        y = pd.Series([0.03, 0.04], index=[3, 4])
        assert _r_squared(x, y) is None


class TestBenchmarkCorrelation:
    @staticmethod
    def _dates(n):
        return pd.date_range("2024-01-01", periods=n, freq="D")

    @staticmethod
    def _fund_frame(dates, prices, reset_index=False):
        df = pd.DataFrame({"tarih": dates, "fiyat": prices})
        return df.reset_index(drop=True) if reset_index else df

    @staticmethod
    def _fund_prices(rets):
        return (1 + rets).cumprod() * 50

    def test_fund_tracking_mix_has_high_correlation(self):
        # Uretimdeki karma kiyas serisi fiyat degil, 0.0'dan baslayan yuzde
        # getiri seviyesidir (pages/home.py: mix_cum = 0.0; mix_cum += bm * agirlik).
        dates = self._dates(40)
        rng = np.random.default_rng(0)
        mix_rets = rng.normal(0.001, 0.01, len(dates)) * 100  # yuzde puan
        mix_series = pd.Series(np.cumsum(mix_rets), index=dates)
        fund_rets = mix_rets / 100 * 2 + rng.normal(0, 0.0005, len(dates))
        corr = benchmark_correlation(self._fund_frame(dates, self._fund_prices(fund_rets)), mix_series)
        assert corr is not None
        assert corr > 0.99

    def test_range_index_fund_frame_still_correlates(self):
        # Fon verisi reset_index(drop=True) sonrasi RangeIndex tasir; karma
        # kiyas serisi tarih indekslidir. Eski kod bu durumda hep None dondururdu.
        dates = self._dates(30)
        rng = np.random.default_rng(2)
        mix_rets = rng.normal(0.001, 0.01, len(dates)) * 100
        mix_series = pd.Series(np.cumsum(mix_rets), index=dates)
        fund_rets = mix_rets / 100 + rng.normal(0, 0.0005, len(dates))
        fund_df = self._fund_frame(dates, self._fund_prices(fund_rets), reset_index=True)
        corr = benchmark_correlation(fund_df, mix_series)
        assert corr is not None
        assert corr > 0.9

    def test_mix_level_starting_at_zero_still_correlates(self):
        # Seviye 0.0 iken pct_change +/-inf uretir ve dropna inf'i temizlemez;
        # gunluk getiri diff ile alinmali.
        dates = self._dates(8)
        mix_rets = np.array([0.0, 0.0, 1.0, -0.5, 0.8, 1.2, -0.3, 0.4])
        mix_series = pd.Series(np.cumsum(mix_rets), index=dates)
        fund_rets = mix_rets / 100
        corr = benchmark_correlation(self._fund_frame(dates, self._fund_prices(fund_rets)), mix_series)
        assert corr is not None
        assert corr > 0.99

    def test_non_finite_mix_values_are_ignored(self):
        dates = self._dates(20)
        rng = np.random.default_rng(3)
        mix_rets = rng.normal(0.001, 0.01, len(dates)) * 100
        mix_series = pd.Series(np.cumsum(mix_rets), index=dates)
        mix_series.iloc[5] = np.inf
        fund_rets = mix_rets / 100 + rng.normal(0, 0.0005, len(dates))
        corr = benchmark_correlation(self._fund_frame(dates, self._fund_prices(fund_rets)), mix_series)
        assert corr is not None
        assert corr > 0.9

    def test_mix_starting_later_still_correlates(self):
        dates = self._dates(40)
        rng = np.random.default_rng(1)
        mix_rets = rng.normal(0.001, 0.01, len(dates)) * 100
        mix_series = pd.Series(np.cumsum(mix_rets), index=dates)
        mix_series.iloc[:10] = np.nan
        fund_rets = mix_rets / 100 * 1.5 + rng.normal(0, 0.0005, len(dates))
        corr = benchmark_correlation(self._fund_frame(dates, self._fund_prices(fund_rets)), mix_series)
        assert corr is not None
        assert corr > 0.9

    def test_too_few_overlapping_dates_returns_none(self):
        dates = self._dates(3)
        mix_series = pd.Series([0.0, 1.0, 2.0], index=dates)
        fund_df = pd.DataFrame({"tarih": dates, "fiyat": [50.0, 51.0, 52.0]})
        assert benchmark_correlation(fund_df, mix_series) is None

    def test_missing_columns_returns_none(self):
        dates = self._dates(10)
        mix_series = pd.Series(np.cumsum(np.ones(10)), index=dates)
        fund_df = pd.DataFrame({"tarih": dates})
        assert benchmark_correlation(fund_df, mix_series) is None

    def test_empty_inputs_return_none(self):
        assert benchmark_correlation(pd.DataFrame(), pd.Series(dtype=float)) is None
        assert benchmark_correlation(None, None) is None


class TestCalculateFundMetrics:
    def test_empty_fund_dict(self, sample_rf_series, sample_market_prices):
        result = calculate_fund_metrics({}, sample_rf_series, sample_market_prices)
        assert result == {}

    def test_single_fund(self, sample_fund_dict, sample_rf_series, sample_market_prices):
        result = calculate_fund_metrics(sample_fund_dict, sample_rf_series, sample_market_prices)
        assert "TESTFON" in result
        m = result["TESTFON"]
        assert METRIC_TOTAL_RETURN in m
        assert METRIC_SHARPE in m
        assert METRIC_SORTINO in m
        assert METRIC_VOLATILITY in m
        assert METRIC_MAX_DRAWDOWN in m
        assert METRIC_VAR in m
        assert METRIC_CVAR in m
        assert METRIC_BETA in m
        assert METRIC_ALPHA in m
        assert METRIC_INFORMATION_RATIO in m
        assert METRIC_TREYNOR in m
        assert METRIC_ANNUALIZED_RETURN in m

    def test_metrics_reasonable(self, sample_fund_dict, sample_rf_series, sample_market_prices):
        result = calculate_fund_metrics(sample_fund_dict, sample_rf_series, sample_market_prices)
        m = result["TESTFON"]
        assert isinstance(m[METRIC_TOTAL_RETURN], float)
        assert isinstance(m[METRIC_SHARPE], float)
        assert m[METRIC_VOLATILITY] > 0

    def test_multiple_funds(self, sample_rf_series, sample_market_prices):
        dates = pd.date_range("2024-01-01", periods=100, freq="B")
        np.random.seed(1)
        fund_dict = {}
        for kod in ["FONA", "FONB"]:
            prices = 100 * np.exp(np.random.normal(0.0008, 0.015, 100).cumsum())
            fund_dict[kod] = pd.DataFrame({"tarih": dates, "fiyat": prices})
        result = calculate_fund_metrics(fund_dict, sample_rf_series, sample_market_prices)
        assert len(result) == 2

    def test_empty_dataframe(self, sample_rf_series, sample_market_prices):
        fund_dict = {"EMPTY": pd.DataFrame()}
        result = calculate_fund_metrics(fund_dict, sample_rf_series, sample_market_prices)
        assert result == {}

    def test_short_dataframe(self, sample_rf_series, sample_market_prices):
        dates = pd.date_range("2024-01-01", periods=2, freq="B")
        df = pd.DataFrame({"tarih": dates, "fiyat": [100, 101]})
        fund_dict = {"SHORT": df}
        result = calculate_fund_metrics(fund_dict, sample_rf_series, sample_market_prices)
        assert result == {"SHORT": {}} or result == {}

    def test_string_prices_are_coerced(self, sample_rf_series, sample_market_prices):
        # Sayisal gorunen metin fiyatlar maskeyi gecer; pct_change ve toplam
        # getiri oraninda TypeError vermemeli ve metrik dogru olmali.
        dates = pd.date_range("2024-01-01", periods=5, freq="B")
        string_prices = ["100.5", "101.2", "99.8", "102.4", "103.1"]
        df_str = pd.DataFrame({"tarih": dates, "fiyat": string_prices})
        df_normal = pd.DataFrame(
            {"tarih": dates, "fiyat": [50.0, 50.5, 49.9, 51.2, 51.8]}
        )
        result = calculate_fund_metrics(
            {"STR": df_str, "NORMAL": df_normal},
            sample_rf_series,
            sample_market_prices,
        )
        assert "STR" in result and "NORMAL" in result
        assert result["STR"][METRIC_TOTAL_RETURN] == pytest.approx(
            round((103.1 / 100.5 - 1) * 100, 2)
        )

    def test_none_dataframe_is_skipped(self, sample_fund_dict, sample_rf_series, sample_market_prices):
        fund_dict = {"NONE": None, **sample_fund_dict}
        result = calculate_fund_metrics(fund_dict, sample_rf_series, sample_market_prices)
        assert "NONE" not in result
        assert "TESTFON" in result

    def test_empty_benchmark_returns_none_for_market_metrics(
        self, sample_fund_dict, sample_rf_series
    ):
        result = calculate_fund_metrics(
            sample_fund_dict, sample_rf_series, pd.Series(dtype=float)
        )
        m = result["TESTFON"]
        for metric in (
            METRIC_BETA,
            METRIC_TREYNOR,
            METRIC_ALPHA,
            METRIC_INFORMATION_RATIO,
            METRIC_R_SQUARED,
        ):
            assert m[metric] is None, f"{metric} should be unmeasurable, got {m[metric]}"
        # Benchmarksiz metrikler hala sayisal olmali
        assert isinstance(m[METRIC_SHARPE], float)
        assert isinstance(m[METRIC_VOLATILITY], float)

    def test_single_overlap_date_returns_none_for_market_metrics(
        self, sample_fund_dict, sample_rf_series
    ):
        # Fonun yalnizca tek bir gunuyle ortusen benchmark
        first_date = pd.to_datetime(sample_fund_dict["TESTFON"]["tarih"]).iloc[0]
        market = pd.Series([1000.0], index=[first_date])
        result = calculate_fund_metrics(sample_fund_dict, sample_rf_series, market)
        m = result["TESTFON"]
        for metric in (
            METRIC_BETA,
            METRIC_TREYNOR,
            METRIC_ALPHA,
            METRIC_INFORMATION_RATIO,
            METRIC_R_SQUARED,
        ):
            assert m[metric] is None, f"{metric} should be unmeasurable, got {m[metric]}"

    def test_empty_rf_returns_none_for_rf_based_ratios(
        self, sample_fund_dict, sample_market_prices
    ):
        result = calculate_fund_metrics(
            sample_fund_dict, pd.Series(dtype=float), sample_market_prices
        )
        m = result["TESTFON"]
        # Risksiz getiri gerektiren oranlar olculemez
        assert m[METRIC_SHARPE] is None
        assert m[METRIC_SORTINO] is None
        assert m[METRIC_TREYNOR] is None
        assert m[METRIC_ALPHA] is None
        # Risksiz getiri gerektirmeyen metrikler etkilenmemeli
        assert isinstance(m[METRIC_BETA], float)
        assert isinstance(m[METRIC_VOLATILITY], float)
        assert isinstance(m[METRIC_INFORMATION_RATIO], float)

    def test_zero_vol_returns_none_for_sharpe(self):
        dates = pd.date_range("2024-01-01", periods=50, freq="B")
        fund_dict = {"FLAT": pd.DataFrame({"tarih": dates, "fiyat": [100] * 50})}
        rf = pd.Series([0.0005] * 50, index=dates)
        market = pd.Series(np.linspace(1000, 1100, 50), index=dates)
        m = calculate_fund_metrics(fund_dict, rf, market)["FLAT"]
        assert m[METRIC_SHARPE] is None
        assert m[METRIC_SORTINO] is None


class TestCalculateMixMetrics:
    def test_none_series(self, sample_rf_series, sample_market_prices):
        assert calculate_mix_metrics(None, sample_rf_series, sample_market_prices) == {}

    def test_empty_series(self, sample_rf_series, sample_market_prices):
        assert calculate_mix_metrics(pd.Series([], dtype=float), sample_rf_series, sample_market_prices) == {}

    def test_valid_series(self, sample_rf_series, sample_market_prices):
        dates = pd.date_range("2024-01-01", periods=100, freq="B")
        series = pd.Series(np.linspace(0, 10, 100), index=dates)
        result = calculate_mix_metrics(series, sample_rf_series, sample_market_prices, "Test Mix")
        assert result
        assert METRIC_TOTAL_RETURN in result
        assert METRIC_SHARPE in result

    def test_short_series(self, sample_rf_series, sample_market_prices):
        series = pd.Series([0, 1])
        result = calculate_mix_metrics(series, sample_rf_series, sample_market_prices)
        assert result == {}

    def test_empty_benchmark_returns_none_for_market_metrics(self, sample_rf_series):
        dates = pd.date_range("2024-01-01", periods=100, freq="B")
        series = pd.Series(np.linspace(0, 10, 100), index=dates)
        result = calculate_mix_metrics(
            series, sample_rf_series, pd.Series(dtype=float), "Test Mix"
        )
        for metric in (
            METRIC_BETA,
            METRIC_TREYNOR,
            METRIC_ALPHA,
            METRIC_INFORMATION_RATIO,
            METRIC_R_SQUARED,
        ):
            assert result[metric] is None, f"{metric} should be unmeasurable, got {result[metric]}"

    def test_empty_rf_returns_none_for_rf_based_ratios(self, sample_market_prices):
        dates = pd.date_range("2024-01-01", periods=100, freq="B")
        series = pd.Series(np.linspace(0, 10, 100), index=dates)
        result = calculate_mix_metrics(
            series, pd.Series(dtype=float), sample_market_prices, "Test Mix"
        )
        assert result[METRIC_SHARPE] is None
        assert result[METRIC_SORTINO] is None
        assert result[METRIC_TREYNOR] is None
        assert result[METRIC_ALPHA] is None
        assert isinstance(result[METRIC_BETA], float)


class TestGetFundBenchmarks:
    def test_returns_dict_with_keys(self):
        result = get_fund_benchmarks("TEST")
        assert "benchmarks" in result
        assert "source" in result
        assert "message" in result

    def test_known_fund(self):
        result = get_fund_benchmarks("MAC")
        assert isinstance(result["benchmarks"], list)


class TestEdgeCases:
    def test_single_fund_no_benchmark(self):
        dates = pd.date_range("2024-01-01", periods=50, freq="B")
        np.random.seed(5)
        prices = 100 * np.exp(np.random.normal(0.001, 0.02, 50).cumsum())
        fund_dict = {"EDGE": pd.DataFrame({"tarih": dates, "fiyat": prices})}
        rf = pd.Series([0.0005] * 50, index=dates)
        market = pd.Series(np.linspace(1000, 1100, 50), index=dates)
        result = calculate_fund_metrics(fund_dict, rf, market)
        assert "EDGE" in result

    def test_all_same_prices(self):
        dates = pd.date_range("2024-01-01", periods=50, freq="B")
        prices = [100] * 50
        fund_dict = {"FLAT": pd.DataFrame({"tarih": dates, "fiyat": prices})}
        rf = pd.Series([0.0005] * 50, index=dates)
        market = pd.Series(np.linspace(1000, 1100, 50), index=dates)
        result = calculate_fund_metrics(fund_dict, rf, market)
        assert "FLAT" in result
        m = result["FLAT"]
        if m:
            assert m[METRIC_TOTAL_RETURN] == 0.0

    def test_missing_columns(self, sample_rf_series, sample_market_prices):
        df = pd.DataFrame({"wrong_col": [1, 2, 3]})
        fund_dict = {"BAD": df}
        result = calculate_fund_metrics(fund_dict, sample_rf_series, sample_market_prices)
        assert result == {}

    def test_negative_prices(self, sample_rf_series, sample_market_prices):
        dates = pd.date_range("2024-01-01", periods=50, freq="B")
        prices = [100] * 25 + [-1] * 25
        fund_dict = {"NEG": pd.DataFrame({"tarih": dates, "fiyat": prices})}
        with warnings.catch_warnings():
            warnings.simplefilter("error", RuntimeWarning)
            result = calculate_fund_metrics(fund_dict, sample_rf_series, sample_market_prices)
        assert "NEG" in result
        m = result["NEG"]
        for metric in (
            METRIC_ANNUALIZED_RETURN,
            METRIC_SHARPE,
            METRIC_SORTINO,
            METRIC_VOLATILITY,
            METRIC_VAR,
            METRIC_CVAR,
        ):
            assert metric in m
            # Sabit fiyat serisinde volatilite sifirdir: Sharpe/Sortino None
            # (olculemez) olabilir; NaN/inf sizmasi yasak.
            value = m[metric]
            assert value is None or math.isfinite(value), f"{metric} NaN/inf: {value}"

    def test_interior_negative_price_dropped(self, sample_rf_series, sample_market_prices):
        dates = pd.date_range("2024-01-01", periods=50, freq="B")
        np.random.seed(7)
        prices = 100 * np.exp(np.random.normal(0.001, 0.01, 50).cumsum())

        prices_with_bad = prices.copy()
        prices_with_bad[20] = -5.0
        with_bad = calculate_fund_metrics(
            {"FON": pd.DataFrame({"tarih": dates, "fiyat": prices_with_bad})},
            sample_rf_series,
            sample_market_prices,
        )
        removed = calculate_fund_metrics(
            {"FON": pd.DataFrame({"tarih": dates.delete(20), "fiyat": np.delete(prices, 20)})},
            sample_rf_series,
            sample_market_prices,
        )

        assert "FON" in with_bad and "FON" in removed
        assert with_bad["FON"][METRIC_ANNUALIZED_RETURN] == pytest.approx(
            removed["FON"][METRIC_ANNUALIZED_RETURN]
        )
        assert math.isfinite(with_bad["FON"][METRIC_ANNUALIZED_RETURN])

    def test_single_negative_return_no_nan(self, sample_rf_series, sample_market_prices):
        """Tek negatif getiri: orneklem std'si tanimsiz, NaN sizmamali."""
        dates = pd.date_range("2024-01-01", periods=50, freq="B")
        prices = np.linspace(100, 150, 50)
        prices[30] = prices[29] * 0.98  # tam olarak bir negatif getiri

        returns = pd.Series(prices).pct_change().dropna()
        assert (returns < 0).sum() == 1
        assert math.isfinite(_downside_vol(returns))

        with warnings.catch_warnings():
            warnings.simplefilter("error", RuntimeWarning)
            result = calculate_fund_metrics(
                {"ONE_NEG": pd.DataFrame({"tarih": dates, "fiyat": prices})},
                sample_rf_series,
                sample_market_prices,
            )

        assert "ONE_NEG" in result
        for metric, value in result["ONE_NEG"].items():
            # Tek negatif getiride Sortino olculemez (None) olabilir; NaN/inf yasak.
            assert value is None or math.isfinite(value), f"{metric} NaN/inf: {value}"
