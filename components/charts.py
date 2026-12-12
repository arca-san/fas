#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Plotly grafik fabrikasi — fiyat ve getiri grafikleri.
"""

import pandas as pd
import plotly.graph_objects as go

from config.constants import METRIC_SHARPE, METRIC_VOLATILITY
from data.fetchers.base import dedupe_dates


def benchmark_full_name(code: str) -> str:
    """Benchmark kodunun tam adini dondur (bilinmiyorsa kodun kendisi)."""
    try:
        from config.benchmarks import benchmark_koda_gore
        info = benchmark_koda_gore(code)
        if info:
            return info["ad"]
    except Exception:
        pass
    try:
        from config.yahoo_benchmarks import yahoo_benchmark_koda_gore
        info = yahoo_benchmark_koda_gore(code)
        if info:
            return info["ad"]
    except Exception:
        pass
    return code

CHART_COLORS = {
    "light": ["#1d4ed8", "#0891b2", "#b45309", "#15803d", "#7c3aed", "#64748b"],
    "dark": ["#60a5fa", "#22d3ee", "#fbbf24", "#4ade80", "#c084fc", "#94a3b8"],
}

CHART_STYLE = {
    "light": {
        "text": "#0f172a",
        "muted": "#55657d",
        "grid": "#e2e8f0",
        "surface": "#ffffff",
        "border": "#e2e8f0",
        "mix": "#0f172a",
    },
    "dark": {
        "text": "#e6edf7",
        "muted": "#94a3b8",
        "grid": "#22304a",
        "surface": "#111a2c",
        "border": "#22304a",
        "mix": "#e6edf7",
    },
}


def normalize_theme(theme) -> str:
    return "dark" if theme == "dark" else "light"


def apply_chart_theme(fig: go.Figure, theme: str = "light") -> go.Figure:
    theme = normalize_theme(theme)
    style = CHART_STYLE[theme]
    fig.update_layout(
        template=None,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=CHART_COLORS[theme],
        font=dict(
            family="Public Sans, system-ui, sans-serif",
            size=12,
            color=style["text"],
        ),
        xaxis=dict(
            gridcolor=style["grid"],
            zerolinecolor=style["grid"],
            linecolor=style["border"],
            automargin=True,
            tickfont=dict(color=style["muted"], size=11),
            title=dict(font=dict(color=style["muted"], size=12)),
        ),
        yaxis=dict(
            gridcolor=style["grid"],
            zerolinecolor=style["grid"],
            linecolor=style["border"],
            automargin=True,
            tickfont=dict(color=style["muted"], size=11),
            title=dict(font=dict(color=style["muted"], size=12)),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(color=style["text"], size=11),
            bgcolor="rgba(0,0,0,0)",
        ),
        hoverlabel=dict(
            bgcolor=style["surface"],
            bordercolor=style["border"],
            font=dict(color=style["text"], family="Public Sans, sans-serif", size=12),
        ),
        margin=dict(l=56, r=24, t=48, b=48),
        title=dict(font=dict(size=14, color=style["text"])),
    )
    return fig


def _rebase_percent_returns(values):
    """Yuzde getiri serisini ilk gecerli degere gore yeniden tabanla.

    ((1 + v/100) / (1 + v0/100) - 1) * 100 ile carpimsal getiri semantigi korunur;
    v0 == 0 iken seri degismez.
    """
    seri = pd.Series(values, dtype="float64")
    gecerli = seri.dropna()
    if gecerli.empty:
        return seri
    taban = 1.0 + float(gecerli.iloc[0]) / 100.0
    if taban == 0.0:
        return seri
    return ((1.0 + seri / 100.0) / taban - 1.0) * 100.0


def create_price_chart(
    fund_dict: dict,
    benchmark_dict: dict = None,
    title: str = "Fon Getiri Grafiği",
    metrics: dict = None,
    mix_benchmark: dict = None,
    correlations: dict = None,
    theme: str = "light",
    fund_names: dict = None,
) -> go.Figure:
    """Fon ve benchmark(lar) kumulatif getiri grafigi."""
    theme = normalize_theme(theme)
    style = CHART_STYLE[theme]
    palette = CHART_COLORS[theme]

    if not fund_dict:
        return apply_chart_theme(go.Figure(), theme)

    date_sets = []
    for kod, df in fund_dict.items():
        if df.empty or "tarih" not in df.columns or "fiyat" not in df.columns:
            continue
        mask = df["tarih"].notna()
        date_sets.append(set(df.loc[mask, "tarih"]))

    if not date_sets:
        return apply_chart_theme(go.Figure(), theme)

    ortak_tarihler = set.intersection(*date_sets) if len(date_sets) > 1 else date_sets[0]
    if not ortak_tarihler:
        return apply_chart_theme(go.Figure(), theme)

    ortak_tarihler = sorted(ortak_tarihler)

    fig = go.Figure()

    for i, (kod, df) in enumerate(fund_dict.items()):
        df_ortak = df[df["tarih"].isin(ortak_tarihler)].sort_values("tarih")
        if df_ortak.empty:
            continue

        mask = df_ortak["fiyat"].gt(0)
        if not mask.any():
            continue
        df_ortak = df_ortak.loc[mask.idxmax():].reset_index(drop=True)
        if df_ortak.empty:
            continue

        bas_fiyat = df_ortak["fiyat"].iloc[0]
        cum_return = (df_ortak["fiyat"] / bas_fiyat - 1.0) * 100.0
        color = palette[i % len(palette)]

        m = metrics.get(kod, {}) if metrics else {}
        sharpe = m.get(METRIC_SHARPE)
        sharpe_str = f"{sharpe:.3f}" if sharpe is not None else "N/A"
        vol = m.get(METRIC_VOLATILITY)
        vol_str = f"{vol:.2f}%" if vol is not None else "N/A"
        corr_val = correlations.get(kod) if correlations else None
        corr_str = f"{corr_val:.4f}" if corr_val is not None else "N/A"

        fig.add_trace(
            go.Scatter(
                x=df_ortak["tarih"],
                y=cum_return,
                mode="lines",
                name=kod,
                meta=(fund_names or {}).get(kod, kod),
                line=dict(color=color, width=2),
                hovertemplate=(
                    f"%{{fullData.name}}<br>"
                    f"Sharpe: {sharpe_str}<br>"
                    f"Volatilite: {vol_str}<br>"
                    f"BM Korelasyon: {corr_str}<extra></extra>"
                ),
            )
        )

    bm_colors = palette[2:] + palette[:2] if len(palette) > 2 else palette

    if benchmark_dict:
        for i, (bm_kod, bm_series) in enumerate(benchmark_dict.items()):
            if bm_series is None or bm_series.empty:
                continue

            bm_filled = bm_series.ffill()
            if bm_filled.dropna().empty:
                continue

            tarihler = list(ortak_tarihler)
            bm_values = _rebase_percent_returns(
                dedupe_dates(bm_filled, col=None).reindex(pd.DatetimeIndex(tarihler)).ffill().values
            ).values

            fig.add_trace(
                go.Scatter(
                    x=tarihler,
                    y=bm_values,
                    mode="lines",
                    name=bm_kod,
                    meta=benchmark_full_name(bm_kod),
                    line=dict(color=bm_colors[i % len(bm_colors)], width=1.5, dash="dash"),
                    hovertemplate=(
                        f"{bm_kod} ({benchmark_full_name(bm_kod)}): "
                        "%{y:.2f}%<extra></extra>"
                    ),
                )
            )

    if mix_benchmark and mix_benchmark.get("series") is not None:
        mix_series = mix_benchmark["series"]
        mix_name = mix_benchmark.get("name", "Karma Kıyas")

        if not mix_series.empty:
            mix_filled = mix_series.ffill()
            tarihler = list(ortak_tarihler)
            mix_values = _rebase_percent_returns(
                dedupe_dates(mix_filled, col=None).reindex(pd.DatetimeIndex(tarihler)).ffill().values
            ).values

            fig.add_trace(
                go.Scatter(
                    x=tarihler,
                    y=mix_values,
                    mode="lines",
                    name=mix_name,
                    meta=mix_name,
                    line=dict(color=style["mix"], width=2.5, dash="dot"),
                    hovertemplate="%{fullData.name}: %{y:.2f}%<extra></extra>",
                )
            )

    fig.update_layout(
        title=title,
        xaxis_title="Tarih",
        yaxis_title="Getiri (%)",
        hovermode="x unified",
        uirevision=True,
        height=460,
    )
    fig = apply_chart_theme(fig, theme)
    fig.update_xaxes(tickformat="%m.%Y", hoverformat="%d.%m.%Y")
    return fig


def create_risk_return_scatter(
    metrics: dict,
    title: str = "Risk-Getiri Saçılım Grafiği",
    theme: str = "light",
) -> go.Figure:
    """Risk (volatilite) ve getiri ekseninde fon konumlarini goster."""
    from config.constants import METRIC_VOLATILITY, METRIC_ANNUALIZED_RETURN

    theme = normalize_theme(theme)
    palette = CHART_COLORS[theme]
    fig = go.Figure()

    for i, (kod, m) in enumerate(metrics.items()):
        risk = m.get(METRIC_VOLATILITY, None)
        getiri = m.get(METRIC_ANNUALIZED_RETURN, None)
        if risk is None or getiri is None:
            continue
        fig.add_trace(
            go.Scatter(
                x=[risk],
                y=[getiri],
                mode="markers+text",
                name=kod,
                text=[kod],
                textposition="top center",
                textfont=dict(size=11),
                marker=dict(
                    size=11,
                    color=palette[i % len(palette)],
                    line=dict(width=1.5, color=CHART_STYLE[theme]["surface"]),
                ),
                hovertemplate="%{text}<br>Risk: %{x:.2f}%<br>Getiri: %{y:.2f}%<extra></extra>",
            )
        )

    fig.update_layout(
        title=title,
        xaxis_title="Risk (Volatilite, %)",
        yaxis_title="Getiri (Yıllık, %)",
        hovermode="closest",
        uirevision=True,
        height=420,
    )
    fig.add_hline(y=0, line_width=1, line_color=CHART_STYLE[theme]["grid"])
    fig.add_vline(x=0, line_width=1, line_color=CHART_STYLE[theme]["grid"])
    return apply_chart_theme(fig, theme)
