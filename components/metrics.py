#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fon metrik hesaplama modulu.
Sharpe, Sortino, Information Ratio, Treynor, Jensen Alpha.
"""

import numpy as np
import pandas as pd
import logging

from typing import Optional

from config.constants import (
    METRIC_VOLATILITY,
    METRIC_DOWNSIDE_VOL,
    METRIC_MAX_DRAWDOWN,
    METRIC_VAR,
    METRIC_CVAR,
    METRIC_SHARPE,
    METRIC_SORTINO,
    METRIC_TREYNOR,
    METRIC_ALPHA,
    METRIC_BETA,
    METRIC_R_SQUARED,
    METRIC_INFORMATION_RATIO,
    METRIC_TOTAL_RETURN,
    METRIC_ANNUALIZED_RETURN,
)
from config.settings import VAR_CONFIDENCE
from data.fetchers.base import dedupe_dates

logger = logging.getLogger(__name__)

TRADING_DAYS = 252


def _annual_return(daily_returns: pd.Series) -> float:
    """Gunluk getirilerden yillandirilmis getiri hesapla (bilesik).

    (1 + r) carpimi pozitif degilse (getiri -%100 veya alti) us alma
    NaN uretir; tabani kucuk bir epsilon ile sinirla.
    """
    n = len(daily_returns)
    if n == 0:
        return 0.0
    growth = float((1 + daily_returns).prod())
    if not np.isfinite(growth):
        return 0.0
    growth = max(growth, np.finfo(float).eps)
    return growth ** (TRADING_DAYS / n) - 1


def _annualized_vol(daily_returns: pd.Series) -> float:
    """Gunluk getirilerden yillik volatilite hesapla."""
    std = daily_returns.std(ddof=1)
    return std * np.sqrt(TRADING_DAYS)


def _downside_vol(daily_returns: pd.Series) -> float:
    """Asagi yonlu yillik volatilite hesapla."""
    neg = daily_returns[daily_returns < 0]
    if len(neg) == 0:
        return 0.0
    std = neg.std(ddof=1)
    if not np.isfinite(std):
        # Tek negatif gozlemde orneklem std'si tanimsizdir (NaN); populasyon
        # std'sine dus (tek deger icin 0.0). NaN metrik sozlugune ve dcc.Store
        # JSON yukune sizip UI'da "nan" olarak gorunurdu.
        std = neg.std(ddof=0)
    return std * np.sqrt(TRADING_DAYS)


def _max_drawdown(daily_returns: pd.Series) -> float:
    """Maksimum dusus (peak-to-trough) yuzdesini hesapla, pozitif deger."""
    if len(daily_returns) == 0:
        return 0.0
    cum = (1 + daily_returns).cumprod()
    # Baslangic sermayesi (1.0) her zaman bir zirve adayidir: cum[0] zaten
    # 1 + r0 oldugu icin ilk getiri negatifse zirve listenin disinda kalir ve
    # dusus 0 gorunurdu. Tek gozlem de gecerli bir tek-nokta dusustur.
    running_max = cum.cummax().clip(lower=1.0)
    drawdown = (cum - running_max) / running_max
    max_dd = drawdown.min()
    return abs(max_dd) * 100


def _value_at_risk(daily_returns: pd.Series) -> float:
    """Tarihsel Value at Risk (VaR) %95 guven duzeyinde, pozitif yuzde.

    Pozitif deger kayip yuzdesini ifade eder; kaybi olmayan (tamamen
    pozitif getirili) bir dagilim icin 0.0 doner.
    """
    if len(daily_returns) < 2:
        return 0.0
    var = np.percentile(daily_returns, (1 - VAR_CONFIDENCE) * 100)
    return max(0.0, -var) * 100


def _conditional_var(daily_returns: pd.Series) -> float:
    """Tarihsel CVaR (Expected Shortfall) %95, pozitif yuzde.

    Pozitif deger kayip yuzdesini ifade eder; kaybi olmayan (tamamen
    pozitif getirili) bir dagilim icin 0.0 doner.
    """
    if len(daily_returns) < 2:
        return 0.0
    threshold = np.percentile(daily_returns, (1 - VAR_CONFIDENCE) * 100)
    tail = daily_returns[daily_returns <= threshold]
    if len(tail) == 0:
        return 0.0
    return max(0.0, -tail.mean()) * 100


def _r_squared(fund_returns: pd.Series, market_returns: pd.Series) -> Optional[float]:
    """R² = korelasyon(fon, benchmark)²

    Yeterli ortak gozlem yoksa ya da korelasyon tanimsizsa None doner:
    olculemeyen bir degeri 0.0 gibi gostermek yanlis yonlendirir.
    """
    common = fund_returns.index.intersection(market_returns.index)
    if len(common) < 3:
        return None
    corr = fund_returns.loc[common].corr(market_returns.loc[common])
    if pd.isna(corr):
        return None
    return round(corr ** 2, 4)


def _round_opt(value: Optional[float], digits: int) -> Optional[float]:
    """None (olculemez) degeri koruyarak yuvarla."""
    return None if value is None else round(value, digits)


def benchmark_correlation(fund_df: pd.DataFrame, mix_series: pd.Series) -> Optional[float]:
    """Fon fiyatlari ile karma kiyas serisi arasindaki Pearson korelasyonu.

    Fon verisi genelde tarih sutunu tasiyan bir RangeIndex DataFrame'tir;
    karma kiyas serisi ise tarih indekslidir. Iki seri de gunluk getiriye
    cevrilmeden once ayni DatetimeIndex'e tasinir, aksi halde indeks kesisimi
    her zaman bos kalir.

    Karma kiyas serisi fiyat degil, yuzde getiri seviyesidir: 0.0'dan baslar ve
    agirlikli benchmark yuzde getirilerinin toplamidir (pages/home.py). Bu yuzden
    gunluk getirisi pct_change ile degil diff ile alinir; seviye 0.0 iken
    pct_change +/-inf uretir ve dropna bunlari temizlemez.

    Ortak tarih sayisi 3'ten azsa, korelasyon tanimsizsa ya da yeterli gecerli
    gozlem yoksa None doner.
    """
    if fund_df is None or mix_series is None or fund_df.empty or mix_series.empty:
        return None
    if "tarih" not in fund_df.columns or "fiyat" not in fund_df.columns:
        return None

    fund_prices = dedupe_dates(pd.Series(
        pd.to_numeric(fund_df["fiyat"], errors="coerce").values,
        index=pd.to_datetime(fund_df["tarih"]),
    ).sort_index(), col=None)
    mix_level = dedupe_dates(pd.Series(
        pd.to_numeric(mix_series, errors="coerce").values,
        index=pd.to_datetime(mix_series.index),
    ).sort_index(), col=None)

    fund_returns = fund_prices.pct_change().replace([np.inf, -np.inf], np.nan).dropna()
    mix_returns = mix_level.diff().replace([np.inf, -np.inf], np.nan).dropna()
    common_idx = fund_returns.index.intersection(mix_returns.index)
    if len(common_idx) < 3:
        return None
    corr = fund_returns.loc[common_idx].corr(mix_returns.loc[common_idx])
    if pd.isna(corr):
        return None
    return round(float(corr), 4)


def calculate_fund_metrics(
    fund_dict: dict,
    rf_daily_returns: pd.Series,
    market_prices: pd.Series,
) -> dict:
    """Her fon icin metrikleri hesapla.

    Parameters
    ----------
    fund_dict : dict
        {"FON_KODU": df, ...} — df'lerde "tarih" ve "fiyat" sutunlari olmali.
    rf_daily_returns : pd.Series
        Gunluk risksiz getiri (onluk form, orn. 0.0012 = %0.12).
        Index tarih olmali, tum fon tarihlerini kapsamali.
    market_prices : pd.Series
        Market benchmark fiyat seviyeleri (index degerleri).
        Index tarih olmali. Fonlarin tarihleriyle ayni olacak sekilde
        reindex edilir.

    Returns
    -------
    dict
        {"FON_KODU": {metric_name: value, ...}, ...}
    """
    results = {}

    # Market getirileri (tekrarli tarih etiketi reindex'i patlatir ve getiriyi
    # cift sayar; kaynakta tekillestir).
    market_returns = dedupe_dates(market_prices, col=None).pct_change().dropna()

    # Risksiz getiri yillik; seri yoksa risksiz bazli oranlar olculemez.
    rf_daily_returns = dedupe_dates(rf_daily_returns, col=None)
    rf_available = not rf_daily_returns.empty
    rf_daily = rf_daily_returns.mean() if rf_available else 0.0
    rf_annual = rf_daily * TRADING_DAYS

    for kod, df in fund_dict.items():
        if df is None or df.empty or "tarih" not in df.columns or "fiyat" not in df.columns:
            continue

        # Ayni tarih birden fazla kez gelirse sonuncusu gecerlidir; aksi halde
        # getiriler cift sayilir ve reindex ValueError verir.
        df_sorted = dedupe_dates(
            df.sort_values("tarih"), col="tarih"
        ).reset_index(drop=True)

        # Gecersiz fiyatlari (NaN, sonsuz, sifir, negatif) ele: bunlar
        # -%100 alti getiri uretip yillandirilmis getiriyi NaN yapar.
        fiyat_numeric = pd.to_numeric(df_sorted["fiyat"], errors="coerce")
        gecerli = np.isfinite(fiyat_numeric) & (fiyat_numeric > 0)
        df_sorted = df_sorted[gecerli].reset_index(drop=True)
        if len(df_sorted) < 3:
            continue

        # Sayisal gorunen metin fiyatlar ("100.5") maskeyi gecer ama
        # pct_change ve toplam getiri oraninda TypeError verir; donusturulmus
        # float degerleri ileri tasi.
        prices = fiyat_numeric[gecerli].reset_index(drop=True)
        tarihler = pd.to_datetime(df_sorted["tarih"])
        daily_returns = prices.pct_change().dropna()
        daily_returns_dates = daily_returns.copy()
        if len(daily_returns_dates) != len(tarihler) - 1:
            daily_returns_dates.index = tarihler[-len(daily_returns_dates):]
        else:
            daily_returns_dates.index = tarihler[1:]

        if len(daily_returns_dates) < 2:
            continue

        # Fon yillandirilmis getiri ve volatilite
        ann_ret = _annual_return(daily_returns_dates)
        vol = _annualized_vol(daily_returns_dates)
        downside = _downside_vol(daily_returns_dates)

        # Market getirileri ile align (tarih bazli). Tekrarli tarih etiketi
        # reindex'i ValueError ile patlatir; iki tarafi da onceden tekillestir.
        market_for_align = dedupe_dates(market_returns, col=None)
        fund_for_align = dedupe_dates(daily_returns_dates, col=None)
        market_aligned = market_for_align.reindex(fund_for_align.index).dropna()
        
        # Common tarihler
        common_dates = fund_for_align.index.intersection(market_aligned.index)
        if len(common_dates) < 2:
            # Benchmark ile yeterli ortak gozlem yok: beta, treynor, alfa ve
            # enformasyon orani olculemez (0.0 olcum gibi gorunurdu).
            beta_val = None
            treynor = None
            jensen = None
            info_ratio = None
        else:
            fund_common = fund_for_align.loc[common_dates]
            market_common = market_aligned.loc[common_dates]
            
            # Beta: Cov(fund, market) / Var(market)
            cov_fm = fund_common.cov(market_common)
            var_m = market_common.var()
            beta_val = cov_fm / var_m if var_m > 0 else None
            
            # Treynor: (Rp - Rf) / Beta
            if rf_available and beta_val is not None and beta_val != 0:
                treynor = (ann_ret - rf_annual) / beta_val
            else:
                treynor = None
            
            # Jensen Alpha: Rp - [Rf + Beta * (Rm - Rf)]
            market_ann_ret = _annual_return(market_common)
            if rf_available and beta_val is not None:
                jensen = ann_ret - (rf_annual + beta_val * (market_ann_ret - rf_annual))
            else:
                jensen = None
            
            # Information Ratio: (Rp - Rm) / Tracking Error
            excess = fund_common - market_common
            te = excess.std(ddof=1) * np.sqrt(TRADING_DAYS)
            if te > 0:
                info_ratio = (excess.mean() * TRADING_DAYS) / te
            else:
                info_ratio = None

        # Sharpe: risksiz seri yoksa ya da volatilite sifirsa oran olculemez
        sharpe = (ann_ret - rf_annual) / vol if rf_available and vol > 0 else None

        # Sortino: risksiz seri yoksa ya da asagi yonlu volatilite sifirsa olculemez
        sortino = (ann_ret - rf_annual) / downside if rf_available and downside > 0 else None

        # Toplam getiri
        total_return = (prices.iloc[-1] / prices.iloc[0] - 1) * 100
        ann_return_pct = ann_ret * 100

        logger.info(
            "%s: ret=%.2f%%, vol=%.2f%%, rf_ann=%.4f, sharpe=%s, beta=%s",
            kod, ann_return_pct, vol * 100, rf_annual,
            "N/A" if sharpe is None else f"{sharpe:.3f}",
            "N/A" if beta_val is None else f"{beta_val:.3f}",
        )

        max_dd = _max_drawdown(daily_returns_dates)
        var_95 = _value_at_risk(daily_returns_dates)
        cvar_95 = _conditional_var(daily_returns_dates)
        r2_val = _r_squared(fund_for_align, market_for_align)

        results[kod] = {
            METRIC_TOTAL_RETURN: round(total_return, 2),
            METRIC_ANNUALIZED_RETURN: round(ann_return_pct, 2),
            METRIC_VOLATILITY: round(vol * 100, 2),
            METRIC_DOWNSIDE_VOL: round(downside * 100, 2),
            METRIC_MAX_DRAWDOWN: round(max_dd, 2),
            METRIC_VAR: round(var_95, 2),
            METRIC_CVAR: round(cvar_95, 2),
            METRIC_SHARPE: _round_opt(sharpe, 3),
            METRIC_SORTINO: _round_opt(sortino, 3),
            METRIC_BETA: _round_opt(beta_val, 3),
            METRIC_TREYNOR: _round_opt(treynor, 3),
            METRIC_ALPHA: _round_opt(jensen, 3),
            METRIC_R_SQUARED: r2_val,
            METRIC_INFORMATION_RATIO: _round_opt(info_ratio, 3),
        }

    return results


def select_fund_benchmark(unvan: str, kyd_fetcher) -> pd.Series:
    """Fon turune gore benchmark sec.

    Altin/gumus/kiymetli madenler -> ATKAP (altin kapanis)
    Diger -> FHISE (hisse senedi fon endeksi)

    Returns
    -------
    pd.Series
        Benchmark fiyat serisi (tarih, fiyat)
    """
    unvan_lower = (unvan or "").lower()
    gold_keywords = ["altin", "gumus", "kiymetli maden", "precious metal", "gold", "silver", "emtia"]
    is_gold = any(kw in unvan_lower for kw in gold_keywords)

    if is_gold:
        symbol = "ATKAP"
    else:
        symbol = "FHISE"

    from datetime import date, timedelta
    end = date.today()
    start = end - timedelta(days=365 * 5)

    try:
        df = kyd_fetcher.get_historical_data(symbol, start, end)
        if not df.empty:
            return pd.Series(
                df["fiyat"].values,
                index=pd.to_datetime(df["tarih"]),
                name=symbol,
            )
    except Exception:
        pass

    return None


def calculate_mix_metrics(
    mix_series: pd.Series,
    rf_daily_returns: pd.Series,
    market_prices: pd.Series,
    mix_name: str = "Mix Benchmark",
) -> dict:
    """Mix benchmark icin metrikleri hesapla.

    Parameters
    ----------
    mix_series : pd.Series
        Mix benchmark getiri serisi (yuzde getiri, %0 baslangicli).
        Index tarih olmali.
    rf_daily_returns : pd.Series
        Gunluk risksiz getiri (onluk form, orn. 0.0012 = %0.12).
    market_prices : pd.Series
        Market benchmark fiyat seviyeleri (index degerleri).
    mix_name : str
        Mix benchmark gorunen adi.

    Returns
    -------
    dict
        {metric_name: value, ...}
    """
    if mix_series is None or mix_series.empty:
        return {}

    # Yuzde getiri serisini decimal getiriyi cevir
    mix_returns_pct = mix_series.dropna()
    if len(mix_returns_pct) < 2:
        return {}

    # Toplam getiri (son deger - ilk deger, zaten %0 baslangicli)
    total_return = mix_returns_pct.iloc[-1] - mix_returns_pct.iloc[0]
    
    # % getiri -> decimal (100'e bol)
    mix_decimal = mix_returns_pct / 100.0 + 1  # 1 ekleyerek fiyat seviyesi yap
    
    # Gunluk getirileri hesapla (pct_change)
    mix_daily = mix_decimal.pct_change().dropna()
    
    if len(mix_daily) < 2:
        return {}

    # Risksiz getiri; seri yoksa risksiz bazli oranlar olculemez.
    rf_daily_returns = dedupe_dates(rf_daily_returns, col=None)
    rf_available = not rf_daily_returns.empty
    rf_daily = rf_daily_returns.mean() if rf_available else 0.0
    rf_annual = rf_daily * TRADING_DAYS

    # Yillandirilmis getiri ve volatilite
    ann_ret = _annual_return(mix_daily)
    vol = _annualized_vol(mix_daily)
    downside = _downside_vol(mix_daily)

    # Market getirileri ile align (tekrarli tarih etiketi reindex'i patlatir)
    mix_for_align = dedupe_dates(mix_daily, col=None)
    market_returns = dedupe_dates(market_prices, col=None).pct_change().dropna()
    market_aligned = market_returns.reindex(mix_for_align.index).dropna()
    common_dates = mix_for_align.index.intersection(market_aligned.index)
    
    if len(common_dates) < 2:
        # Benchmark ile yeterli ortak gozlem yok: olculemeyen metrikler None.
        beta_val = None
        treynor = None
        jensen = None
        info_ratio = None
    else:
        mix_common = mix_for_align.loc[common_dates]
        market_common = market_aligned.loc[common_dates]
        
        cov_fm = mix_common.cov(market_common)
        var_m = market_common.var()
        beta_val = cov_fm / var_m if var_m > 0 else None
        
        if rf_available and beta_val is not None and beta_val != 0:
            treynor = (ann_ret - rf_annual) / beta_val
        else:
            treynor = None
        
        market_ann_ret = _annual_return(market_common)
        if rf_available and beta_val is not None:
            jensen = ann_ret - (rf_annual + beta_val * (market_ann_ret - rf_annual))
        else:
            jensen = None
        
        excess = mix_common - market_common
        te = excess.std(ddof=1) * np.sqrt(TRADING_DAYS)
        if te > 0:
            info_ratio = (excess.mean() * TRADING_DAYS) / te
        else:
            info_ratio = None

    max_dd = _max_drawdown(mix_daily)
    var_95 = _value_at_risk(mix_daily)
    cvar_95 = _conditional_var(mix_daily)
    r2_val = _r_squared(mix_for_align, market_returns)

    sharpe = (ann_ret - rf_annual) / vol if rf_available and vol > 0 else None
    sortino = (ann_ret - rf_annual) / downside if rf_available and downside > 0 else None
    
    ann_return_pct = ann_ret * 100

    return {
        METRIC_TOTAL_RETURN: round(total_return, 2),
        METRIC_ANNUALIZED_RETURN: round(ann_return_pct, 2),
        METRIC_VOLATILITY: round(vol * 100, 2),
        METRIC_DOWNSIDE_VOL: round(downside * 100, 2),
        METRIC_MAX_DRAWDOWN: round(max_dd, 2),
        METRIC_VAR: round(var_95, 2),
        METRIC_CVAR: round(cvar_95, 2),
        METRIC_SHARPE: _round_opt(sharpe, 3),
        METRIC_SORTINO: _round_opt(sortino, 3),
        METRIC_BETA: _round_opt(beta_val, 3),
        METRIC_TREYNOR: _round_opt(treynor, 3),
        METRIC_ALPHA: _round_opt(jensen, 3),
        METRIC_R_SQUARED: r2_val,
        METRIC_INFORMATION_RATIO: _round_opt(info_ratio, 3),
    }


def get_fund_benchmarks(fon_kodu: str, fon_kategori: str = None) -> dict:
    """Fon benchmarklarini al (KAP cache -> KAP scraping -> mapping fallback).

    Parameters
    ----------
    fon_kodu : str
        TEFAS fon kodu (orn: "MAC")
    fon_kategori : str, optional
        Fon kategorisi (orn: "Hisse Senedi Fonu")

    Returns
    -------
    dict
        {
            "benchmarks": [{"kod": str, "agirlik": float}, ...],
            "source": "kap_cache" | "kap_scraping" | "mapping",
            "message": str,
        }
    """
    from data.fetchers.tefas_benchmark_scraper import TefasBenchmarkScraper

    scraper = TefasBenchmarkScraper()
    return scraper.get_fund_benchmarks(fon_kodu, fon_kategori)
