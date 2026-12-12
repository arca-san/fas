# -*- coding: utf-8 -*-
"""Ayni tarihli satirlarin tekillestirilmesi: reindex ValueError regresyonlari."""

import hashlib

import numpy as np
import pandas as pd
import pytest

from components.metrics import calculate_fund_metrics, calculate_mix_metrics
from config.constants import METRIC_BETA
from data.fetchers.base import dedupe_dates
from data.fetchers.kyd_fetcher import KydFetcher
from data.fetchers.tefas_fetcher import TefasFetcher


# ── Yardimci: tekrarli tarih iceren veri ─────────────────────────────
def _duplicated_prices(dates, prices):
    """Ayni gunu iki kez tasiyan fiyat serisi (ikinci deger gecerlidir)."""
    idx = pd.DatetimeIndex(list(dates) + [dates[1]])
    vals = list(prices) + [prices[1] * 1.5]
    return pd.Series(vals, index=idx).sort_index()


class TestDedupeDates:
    def test_dataframe_keeps_last_duplicate(self):
        df = pd.DataFrame({
            "tarih": pd.to_datetime(["2024-01-01", "2024-01-01", "2024-01-02"]),
            "fiyat": [1.0, 2.0, 3.0],
        })
        out = dedupe_dates(df)
        assert len(out) == 2
        assert out["fiyat"].tolist() == [2.0, 3.0]

    def test_series_index_deduped(self):
        s = pd.Series([1.0, 2.0, 3.0], index=pd.to_datetime(
            ["2024-01-01", "2024-01-01", "2024-01-02"]
        ))
        out = dedupe_dates(s, col=None)
        assert not out.index.has_duplicates
        assert out.loc[pd.Timestamp("2024-01-01")] == 2.0

    def test_clean_input_returned_unchanged(self):
        df = pd.DataFrame({"tarih": pd.to_datetime(["2024-01-01", "2024-01-02"]), "fiyat": [1, 2]})
        assert dedupe_dates(df) is df

    def test_empty_input(self):
        empty = pd.DataFrame()
        assert dedupe_dates(empty) is empty
        assert dedupe_dates(None) is None


class TestTefasFetcherDedupe:
    def test_raw_to_dataframe_drops_duplicate_dates(self):
        raw = [
            {"tarih": "2024-01-01", "fonUnvan": "Fon", "fiyat": 1.0},
            {"tarih": "2024-01-01", "fonUnvan": "Fon", "fiyat": 2.0},
            {"tarih": "2024-01-02", "fonUnvan": "Fon", "fiyat": 3.0},
        ]
        df = TefasFetcher._raw_to_dataframe(raw, "AAA")
        assert len(df) == 2
        assert not pd.to_datetime(df["tarih"]).duplicated().any()
        # Son deger korunur
        assert df.loc[df["tarih"] == pd.Timestamp("2024-01-01"), "fiyat"].iloc[0] == 2.0

    def test_cached_parquet_with_duplicate_dates_is_deduped(self, tmp_path, monkeypatch):
        fetcher = TefasFetcher(cache_dir=tmp_path, cache_ttl_hours=24)
        key = hashlib.md5("5y_AAA".encode()).hexdigest()
        path = fetcher._cache_path(key)
        pd.DataFrame({
            "tarih": pd.to_datetime(["2024-01-01", "2024-01-01", "2024-01-02"]),
            "fon_kodu": ["AAA"] * 3,
            "fon_unvan": ["Fon"] * 3,
            "fiyat": [1.0, 2.0, 3.0],
        }).to_parquet(path, index=False)

        def _no_network(*args, **kwargs):
            raise AssertionError("cache varken aga cikilmamali")

        monkeypatch.setattr("data.fetchers._tefas_api.fon_5y_fiyat", _no_network)
        df = fetcher.get_historical_data("AAA")
        assert not pd.to_datetime(df["tarih"]).duplicated().any()
        assert len(df) == 2

    def test_unique_dates_unchanged(self):
        raw = [
            {"tarih": "2024-01-01", "fonUnvan": "Fon", "fiyat": 1.0},
            {"tarih": "2024-01-02", "fonUnvan": "Fon", "fiyat": 3.0},
        ]
        df = TefasFetcher._raw_to_dataframe(raw, "AAA")
        assert df["fiyat"].tolist() == [1.0, 3.0]
        assert len(df) == 2


class _StubResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


class _StubSession:
    def __init__(self, payload):
        self._payload = payload
        self.headers = {}

    def get(self, *args, **kwargs):
        return _StubResponse(self._payload)


class TestKydFetcherDedupe:
    def test_api_payload_drops_duplicate_dates(self):
        fetcher = KydFetcher.__new__(KydFetcher)
        fetcher.timeout = 5
        fetcher.session = _StubSession({
            "status": "success",
            "data": [
                {"hisTs": "2024-01-01", "clval": "1.0"},
                {"hisTs": "2024-01-01", "clval": "2.0"},
                {"hisTs": "2024-01-02", "clval": "3.0"},
            ],
        })
        df = fetcher._fetch_from_api("FHISE")
        assert len(df) == 2
        assert not pd.to_datetime(df["tarih"]).duplicated().any()

    def test_cached_parquet_with_duplicate_dates_is_deduped(self, tmp_path):
        fetcher = KydFetcher(cache_dir=tmp_path, cache_ttl_hours=24)
        path = fetcher._cache_path(fetcher._cache_key("FHISE"))
        pd.DataFrame({
            "tarih": pd.to_datetime(["2024-01-01", "2024-01-01", "2024-01-02"]),
            "fiyat": [1.0, 2.0, 3.0],
            "endeks_kodu": ["FHISE"] * 3,
        }).to_parquet(path, index=False)
        df = fetcher.get_historical_data("FHISE")
        assert not pd.to_datetime(df["tarih"]).duplicated().any()
        assert len(df) == 2


class TestMetricsDedupe:
    def test_fund_metrics_survives_duplicate_market_dates(self, sample_fund_dict, sample_rf_series):
        dates = pd.date_range("2024-01-01", periods=100, freq="B")
        market = _duplicated_prices(dates, np.linspace(1000, 1100, 100))

        result = calculate_fund_metrics(sample_fund_dict, sample_rf_series, market)
        assert "TESTFON" in result
        assert result["TESTFON"][METRIC_BETA] is not None

    def test_fund_metrics_survives_duplicate_fund_dates(self, sample_rf_series, sample_market_prices):
        dates = pd.date_range("2024-01-01", periods=100, freq="B")
        prices = 100 * np.exp(np.linspace(0, 0.1, 100))
        df = pd.DataFrame({
            "tarih": list(dates) + [dates[1]],
            "fiyat": list(prices) + [prices[1] * 1.2],
        }).sort_values("tarih")

        result = calculate_fund_metrics({"DUP": df}, sample_rf_series, sample_market_prices)
        assert "DUP" in result

    def test_mix_metrics_survives_duplicate_market_dates(self, sample_rf_series):
        dates = pd.date_range("2024-01-01", periods=100, freq="B")
        mix = pd.Series(np.linspace(0, 5, 100), index=dates)
        market = _duplicated_prices(dates, np.linspace(1000, 1100, 100))

        result = calculate_mix_metrics(mix, sample_rf_series, market)
        assert result
        assert result[METRIC_BETA] is not None

    def test_duplicate_dates_do_not_double_count_returns(self, sample_rf_series):
        """Tekrarli tarih, getiriyi iki kez saymamali: sonuc tekil seriyle ayni olmali."""
        dates = pd.date_range("2024-01-01", periods=100, freq="B")
        market = _duplicated_prices(dates, np.linspace(1000, 1100, 100))
        market_clean = dedupe_dates(market, col=None)
        df = pd.DataFrame({
            "tarih": list(dates) + [dates[1]],
            "fiyat": list(np.linspace(100, 110, 100)) + [105.0],
        }).sort_values("tarih")
        df_clean = dedupe_dates(df, col="tarih")

        dup = calculate_fund_metrics({"DUP": df}, sample_rf_series, market)
        clean = calculate_fund_metrics({"DUP": df_clean}, sample_rf_series, market_clean)
        assert dup == clean

    def test_unique_inputs_produce_identical_results(self, sample_fund_dict, sample_rf_series, sample_market_prices):
        once = calculate_fund_metrics(sample_fund_dict, sample_rf_series, sample_market_prices)
        sonra = calculate_fund_metrics(sample_fund_dict, sample_rf_series, sample_market_prices)
        assert once == sonra
