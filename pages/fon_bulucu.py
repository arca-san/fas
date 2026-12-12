#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fon Bulucu — kategorideki fonlari dönemsel getiri ve yönetici basari metriklerine
gore karsilastirir.
"""

import dash
from dash import html, dcc, callback, Output, Input, State, ALL
import dash_bootstrap_components as dbc
import pandas as pd
import plotly.graph_objects as go
from datetime import date, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np

from data.fetchers import _tefas_api
from data.fetchers.tefas_fetcher import TefasFetcher
from components.metrics import calculate_fund_metrics, _max_drawdown
from components.charts import apply_chart_theme
from components.format import format_metric
from config.logger import get_logger
from config.constants import (
    METRIC_SHARPE, METRIC_SORTINO, METRIC_ALPHA,
    METRIC_INFORMATION_RATIO, METRIC_TOTAL_RETURN,
    METRIC_ANNUALIZED_RETURN, METRIC_VOLATILITY,
    METRIC_MAX_DRAWDOWN, METRIC_DESCRIPTIONS,
)
from tlref_scraper import TLREFScraper, TLREFConverter


def _sort_value(metrics: dict, kod: str, metric: str, fallback: float) -> float:
    """Siralama icin metrik degeri; olculemeyen (None) deger fallback'e duser."""
    value = metrics.get(kod, {}).get(metric)
    return fallback if value is None else value


logger = get_logger(__name__)
dash.register_page(__name__, path="/fon-bulucu", title="Fon Bulucu · FAS", description="Kategori ve vade seçin; en yüksek getirili fonları yönetici metrikleriyle karşılaştırın.", image="og-image.png")

# ── Fon türlerini yükle ────────────────────────────────────────────
try:
    _FON_TURLERI = _tefas_api.fon_tur_listesi()
    logger.info("Fon turleri yuklendi: %s adet", len(_FON_TURLERI))
except Exception as exc:
    logger.warning("Fon turleri yuklenemedi: %s", exc)
    _FON_TURLERI = []

# ── Dönem tanımları ─────────────────────────────────────────────────
PERIOD_FIELD_MAP = {
    "1a": "getiri1a",
    "3a": "getiri3a",
    "6a": "getiri6a",
    "yb": "getiriyb",
    "1y": "getiri1y",
    "3y": "getiri3y",
    "5y": "getiri5y",
}

PERIOD_LABELS = {
    "1a": "1 Ay",
    "3a": "3 Ay",
    "6a": "6 Ay",
    "yb": "Yılbaşından Bu Yana",
    "1y": "1 Yıl",
    "3y": "3 Yıl",
    "5y": "5 Yıl",
}

_DEFAULT_PERIOD = "1y"

# Varsayilan donem (en uzun): 5 yil
def _max_period_days(period_key: str) -> int:
    mapping = {"1a": 30, "3a": 90, "6a": 180, "yb": 0, "1y": 365, "3y": 1095, "5y": 1825}
    return mapping.get(period_key, 365)


# ── Favoriler ────────────────────────────────────────────────────────
def _is_fav(kod: str, fav_list: list) -> bool:
    return kod in (fav_list or [])


def _fmt_fav_btn(kod: str, fav_list: list) -> html.Button:
    is_fav = _is_fav(kod, fav_list)
    icon = "bi-star-fill" if is_fav else "bi-star"
    return html.Button(
        html.I(className=f"bi {icon}"),
        id={"type": "fb-fav", "index": kod},
        className=f"fas-favorite{' is-active' if is_fav else ''}",
        n_clicks=0,
        **{
            "aria-label": f"{kod} fonunu favorilerden çıkar" if is_fav else f"{kod} fonunu favorilere ekle",
            "aria-pressed": "true" if is_fav else "false",
        },
    )


# ── Info bar ────────────────────────────────────────────────────────
info_bar = dbc.Alert(
    [
        html.I(className="bi bi-info-circle me-2"),
        "Seçtiğiniz kategoride belirlediğiniz vadede en yüksek getirili fonları, "
        "fon yöneticisi başarı metriklerine (Alpha, Sharpe, Information Ratio) göre karşılaştırın.",
        html.A(
            " Metodoloji",
            href="/detayli-bilgi",
            className="alert-link ms-1",
        ),
    ],
    color="info",
    dismissable=False,
    className="py-2 mb-4",
)

layout = dbc.Container(
    [
        dcc.Store(id="fav-store", storage_type="local"),
        dcc.Store(id="fb-cache"),
        html.Div(
            [
                html.H1("Fon Bulucu"),
                html.P(
                    "Kategori ve vade seçin; en yüksek getirili fonları yönetici "
                    "metrikleriyle karşılaştırın.",
                    className="fas-lead",
                ),
            ],
            className="fas-page-header",
        ),
        info_bar,
        dbc.Card(
            [
                dbc.CardBody(
                    [
                        dbc.Row(
                            [
                                dbc.Col(
                                    [
                                        html.Label("Kategori", className="fas-label", htmlFor="fb-kategori"),
                                        dcc.Dropdown(
                                            id="fb-kategori",
                                            options=[
                                                {"label": t["sfonTurAciklama"], "value": t["sfonTuru"]}
                                                for t in _FON_TURLERI
                                            ],
                                            placeholder="Kategori seçin...",
                                            clearable=False,
                                        ),
                                    ],
                                    xs=12,
                                    lg=4,
                                ),
                                dbc.Col(
                                    [
                                        html.Fieldset(
                                            [
                                                html.Legend("Vade", className="fas-label"),
                                                dbc.RadioItems(
                                                    id="fb-vade",
                                                    options=[
                                                        {"label": "1 Ay", "value": "1a"},
                                                        {"label": "3 Ay", "value": "3a"},
                                                        {"label": "6 Ay", "value": "6a"},
                                                        {"label": "Yılbaşı", "value": "yb"},
                                                        {"label": "1 Yıl", "value": "1y"},
                                                        {"label": "3 Yıl", "value": "3y"},
                                                        {"label": "5 Yıl", "value": "5y"},
                                                    ],
                                                    value=_DEFAULT_PERIOD,
                                                    inline=True,
                                                    className="fas-chips",
                                                ),
                                            ],
                                            className="fas-fieldset",
                                        ),
                                    ],
                                    xs=12,
                                    lg=4,
                                ),
                                dbc.Col(
                                    [
                                        html.Label("Sıralama", className="fas-label", htmlFor="fb-sort"),
                                        dbc.Select(
                                            id="fb-sort",
                                            options=[
                                                {"label": "Getiri", "value": "getiri"},
                                                {"label": "Sharpe oranı", "value": "sharpe"},
                                                {"label": "Alpha", "value": "alpha"},
                                                {"label": "Sortino oranı", "value": "sortino"},
                                                {"label": "Volatilite", "value": "vol"},
                                                {"label": "Maksimum düşüş", "value": "dd"},
                                            ],
                                            value="getiri",
                                        ),
                                    ],
                                    xs=12,
                                    lg=2,
                                ),
                                dbc.Col(
                                    [
                                        dbc.Button(
                                            [html.I(className="bi bi-search"), "Fonları Bul"],
                                            id="fb-ara-btn",
                                            color="primary",
                                            className="w-100",
                                            n_clicks=0,
                                        ),
                                    ],
                                    xs=12,
                                    lg=2,
                                    className="d-flex align-items-end",
                                ),
                            ],
                            className="g-3 align-items-end",
                        ),
                        html.Div(
                            id="fb-durum",
                            className="fas-status mt-3",
                            role="status",
                            **{"aria-live": "polite"},
                        ),
                    ]
                )
            ],
            className="fas-panel mb-4",
        ),
        html.Div(
            [
                html.I(className="bi bi-funnel"),
                html.P("Filtre seçerek başlayın", className="fas-empty-title"),
                html.P(
                    "Kategori ve vade seçip Fonları Bul’a basın. Sonuçlar özet, tablo ve "
                    "getiri karşılaştırması olarak görünecek.",
                    className="fas-empty-text",
                ),
            ],
            id="fb-empty",
            className="fas-empty",
        ),
        html.Div(
            id="fb-sonuclar",
            style={"display": "none"},
            children=[
                html.Div(id="fb-summary", className="fas-summary-strip mb-3"),
                dbc.Card(
                    [
                        dbc.CardBody(
                            [
                                html.H2("Fon karşılaştırması", className="fas-panel-title"),
                                html.Div(id="fb-tavsiye", className="mb-3"),
                                dcc.Loading(
                                    id="loading-fb-tablo",
                                    type="default",
                                    children=html.Div(id="fb-tablo"),
                                ),
                            ]
                        )
                    ],
                    className="fas-panel mb-4",
                ),
                dbc.Card(
                    [
                        dbc.CardBody(
                            [
                                html.H2("Getiri karşılaştırması", className="fas-panel-title"),
                                html.P(
                                    "Seçili vadede fonların yüzde getirisi.",
                                    className="fas-panel-subtitle",
                                ),
                                dcc.Loading(
                                    dcc.Graph(
                                        id="fb-grafik",
                                        config={"displayModeBar": False, "responsive": True},
                                    ),
                                ),
                            ]
                        )
                    ],
                    className="fas-panel",
                ),
            ],
        ),
    ],
    fluid=True,
    className="px-0",
)


# ── Callback: arama ─────────────────────────────────────────────────
@callback(
    Output("fb-sonuclar", "style"),
    Output("fb-empty", "style"),
    Output("fb-summary", "children"),
    Output("fb-cache", "data"),
    Output("fb-grafik", "figure"),
    Output("fb-durum", "children"),
    Input("fb-ara-btn", "n_clicks"),
    State("fb-kategori", "value"),
    State("fb-vade", "value"),
    State("fb-sort", "value"),
    State("theme-store", "data"),
    prevent_initial_call=True,
)
def fonlari_bul(n_clicks, kategori_kod, vade, sort_key, theme):
    if not kategori_kod:
        return {"display": "none"}, {"display": "flex"}, None, None, go.Figure(), "Lütfen bir kategori seçin."

    period_field = PERIOD_FIELD_MAP.get(vade, "getiri1y")
    period_label = PERIOD_LABELS.get(vade, vade)

    # 1. Tüm fon getirilerini çek (kategori filtresiyle)
    try:
        fonlar = _tefas_api.fonlar_donemsel_getiri(fon_tipi="YAT", fon_tur_kod=kategori_kod)
    except Exception as exc:
        logger.warning("Fon getirileri cekilemedi: %s", exc)
        return {"display": "none"}, {"display": "flex"}, None, None, go.Figure(), \
            "Veriye ulaşılamadı. TEFAS yanıt vermiyor olabilir."

    if not fonlar:
        return {"display": "none"}, {"display": "flex"}, None, None, go.Figure(), \
            "Bu kategoride fon bulunamadı."

    # 2. Getirisi olan fonlari filtrele ve sirala
    fon_list = []
    for f in fonlar:
        val = f.get(period_field)
        if val is not None:
            fon_list.append((f["fonKodu"], f["fonUnvan"], float(val)))
    fon_list.sort(key=lambda x: x[2], reverse=True)

    if not fon_list:
        return {"display": "none"}, {"display": "flex"}, None, None, go.Figure(), \
            f"Bu vadede ({period_label}) getiri verisi olan fon bulunamadı."

    # En fazla 10 fon
    top_fonlar = fon_list[:10]
    fon_kodlari = [f[0] for f in top_fonlar]

    # 3. Detayli metrikler icin veri cek
    try:
        max_days = _max_period_days(vade)
        end_date = date.today()
        if vade == "yb":
            start_date = date(end_date.year, 1, 1)
        else:
            start_date = end_date - timedelta(days=max_days)

        fetcher = TefasFetcher()
        fund_dict = {}
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(fetcher.get_historical_data, kod, start_date, end_date): kod for kod in fon_kodlari}
            for future in as_completed(futures):
                kod = futures[future]
                try:
                    df = future.result()
                    if not df.empty and len(df) >= 3:
                        fund_dict[kod] = df
                except Exception as exc:
                    logger.warning("Veri cekme hatasi %s: %s", kod, exc)

        if not fund_dict:
            return {"display": "none"}, {"display": "flex"}, None, None, go.Figure(), \
                "Fon verileri çekilemedi."

        # Risksiz getiri ve market benchmark
        first_df = list(fund_dict.values())[0]
        rf_daily = _load_rf_for_period(first_df["tarih"])

        # Market (kategoriye gore)
        fon_unvan_map = {}
        for f in fonlar:
            fon_unvan_map[f["fonKodu"]] = f["fonUnvan"]
        market_prices = _load_market_for_category(fon_kodlari, fon_unvan_map)

        # Metrik hesapla
        metrics = calculate_fund_metrics(fund_dict, rf_daily, market_prices)

        if not metrics:
            return {"display": "none"}, {"display": "flex"}, None, None, go.Figure(), \
                "Metrikler hesaplanamadı."

        # Sıralama
        SORT_MAP = {
            "getiri": (lambda x: x[2], True),
            "sharpe": (lambda x: _sort_value(metrics, x[0], METRIC_SHARPE, -9999), True),
            "alpha":  (lambda x: _sort_value(metrics, x[0], METRIC_ALPHA, -9999), True),
            "sortino":(lambda x: _sort_value(metrics, x[0], METRIC_SORTINO, -9999), True),
            "vol":    (lambda x: _sort_value(metrics, x[0], METRIC_VOLATILITY, 9999), False),
            "dd":     (lambda x: _sort_value(metrics, x[0], METRIC_MAX_DRAWDOWN, 9999), False),
        }
        if sort_key in SORT_MAP:
            key_fn, reverse = SORT_MAP[sort_key]
            top_fonlar = sorted(top_fonlar, key=key_fn, reverse=reverse)

        # 4. Grafik
        fig = _build_bar_chart(top_fonlar, period_field, period_label, fon_kodlari, theme)

        # 5. Cache verisini hazirla (JSON uyumlu)
        cached = {
            "top_fonlar": [[k, u, g] for k, u, g in top_fonlar],
            "metrics": {k: {mk: (float(v) if not isinstance(v, str) and v is not None else v) for mk, v in m.items()} for k, m in metrics.items()},
            "fon_unvan_map": fon_unvan_map,
            "fon_kodlari": fon_kodlari,
            "period_field": period_field,
            "period_label": period_label,
        }
        try:
            son_tarih = max(pd.to_datetime(df["tarih"]).max() for df in fund_dict.values())
            veri_notu = f" · Veri: {son_tarih.strftime('%d.%m.%Y')}"
        except Exception:
            veri_notu = ""
        durum = f"{period_label} vadede en yüksek getirili {len(top_fonlar)} fon listelendi{veri_notu}."
        summary = _build_summary_strip(top_fonlar, period_label)

        return {"display": "block"}, {"display": "none"}, summary, cached, fig, durum
    except Exception:
        logger.exception("Fon bulucu hatasi")
        return {"display": "none"}, {"display": "flex"}, None, None, go.Figure(), \
            "Analiz tamamlanamadı. Lütfen yeniden deneyin."


def _build_summary_strip(top_fonlar, period_label):
    if not top_fonlar:
        return None
    best = top_fonlar[0]
    average = sum(f[2] for f in top_fonlar) / len(top_fonlar)
    items = [
        ("Fon", str(len(top_fonlar))),
        ("Dönem", period_label),
        ("En iyi getiri", f"{best[0]} · %{best[2]:.2f}".replace(".", ",")),
        ("Ortalama", f"%{average:.2f}".replace(".", ",")),
    ]
    return html.Div(
        [
            html.Div(
                [
                    html.Span(label, className="fas-summary-strip-label"),
                    html.Span(value, className="fas-summary-strip-value"),
                ],
                className="fas-summary-strip-item",
            )
            for label, value in items
        ],
        className="fas-summary-strip-inner",
    )


@callback(
    Output("fb-tablo", "children"),
    Output("fb-tavsiye", "children"),
    Input("fb-cache", "data"),
    Input("fav-store", "data"),
    prevent_initial_call=True,
)
def render_table(cached, fav_data):
    if not cached:
        return html.Div(), html.Div()

    top_fonlar = [tuple(t) for t in cached["top_fonlar"]]
    metrics = cached["metrics"]
    fon_unvan_map = cached["fon_unvan_map"]
    period_label = cached["period_label"]

    table = _build_fon_table(
        top_fonlar, metrics, cached["period_field"], period_label, fon_unvan_map, fav_data
    )

    tavsiye = html.P(
        f"Seçili dönem ({period_label}) için en yüksek getirili fonlar listelenmiştir. "
        "Sütun başlıklarına tıklayarak sıralayabilirsiniz. Fon yöneticisi başarısını "
        "değerlendirmek için Alpha, Sharpe ve Information Ratio metriklerine odaklanın.",
        className="fas-help-text",
    )
    return table, tavsiye


def _build_fon_table(top_fonlar, metrics, period_field, period_label, fon_unvan_map, fav_list=None):
    metric_keys = [
        METRIC_SHARPE,
        METRIC_ALPHA,
        METRIC_INFORMATION_RATIO,
        METRIC_SORTINO,
        METRIC_ANNUALIZED_RETURN,
        METRIC_VOLATILITY,
        METRIC_MAX_DRAWDOWN,
    ]
    headers = [html.Th("", scope="col"), html.Th("Fon", scope="col")]
    tooltip_components = []
    for idx, mk in enumerate(metric_keys):
        desc = METRIC_DESCRIPTIONS.get(mk, "")
        header_id = f"fb-hdr-{idx}"
        if desc:
            headers.append(
                html.Th(
                    [
                        mk,
                        html.Button(
                            html.I(className="bi bi-question-circle"),
                            id=header_id,
                            className="fas-help ms-1",
                            **{"aria-label": f"{mk} açıklaması"},
                        ),
                    ],
                    scope="col",
                )
            )
            tooltip_components.append(
                dbc.Tooltip(desc, target=header_id, placement="top", trigger="hover focus")
            )
        else:
            headers.append(html.Th(mk, scope="col"))

    best_vals = {}
    for mk in metric_keys:
        vals = [(kod, m.get(mk)) for kod, m in metrics.items() if m.get(mk) is not None]
        if vals:
            higher_better = mk in (
                METRIC_SHARPE,
                METRIC_ALPHA,
                METRIC_INFORMATION_RATIO,
                METRIC_SORTINO,
                METRIC_ANNUALIZED_RETURN,
            )
            best_vals[mk] = max(vals, key=lambda x: x[1]) if higher_better else min(vals, key=lambda x: x[1])

    rows = []
    for i, (kod, unvan, getiri) in enumerate(top_fonlar):
        m = metrics.get(kod, {})
        is_first = i == 0
        fav_btn = _fmt_fav_btn(kod, fav_list)
        cells = [
            html.Td(fav_btn, className="text-center", style={"width": "44px"}),
            html.Th(html.Strong(kod) if is_first else kod, scope="row"),
        ]
        for mk in metric_keys:
            value = format_metric(mk, m.get(mk))
            is_best = bool(best_vals.get(mk) and best_vals[mk][0] == kod)
            if is_best:
                cells.append(
                    html.Td(
                        [
                            html.I(className="bi bi-arrow-up-right me-1"),
                            value,
                        ],
                        className="fas-num fas-cell-best",
                        **{"aria-label": f"{mk}: {value}, en iyi"},
                    )
                )
            else:
                cells.append(html.Td(value, className="fas-num"))
        rows.append(html.Tr(cells))

    return html.Div(
        [
            html.Div(
                dbc.Table(
                    [
                        html.Caption("Fon karşılaştırma tablosu", className="visually-hidden"),
                        html.Thead(html.Tr(headers)),
                        html.Tbody(rows),
                    ],
                    striped=True,
                    hover=True,
                    size="sm",
                    className="mb-0",
                ),
                className="fas-table-scroll",
            ),
            html.Div(
                [
                    html.I(className="bi bi-arrow-up-right"),
                    "Yeşil ve oklu değerler o metrikte en iyi performansı gösterir.",
                ],
                className="fas-table-note",
            ),
        ]
        + tooltip_components
    )


def _build_bar_chart(top_fonlar, period_field, period_label, fon_kodlari, theme="light"):
    theme = "dark" if theme == "dark" else "light"
    kod_list = [f[0] for f in top_fonlar]
    getiri_list = [f[2] for f in top_fonlar]
    if theme == "dark":
        positive, negative, accent = "#4ade80", "#f87171", "#60a5fa"
    else:
        positive, negative, accent = "#15803d", "#b91c1c", "#1d4ed8"
    colors = [positive if g > 0 else negative for g in getiri_list]
    if colors:
        colors[0] = accent

    fig = go.Figure(
        data=[
            go.Bar(
                x=kod_list,
                y=getiri_list,
                marker_color=colors,
                text=[f"%{g:.2f}".replace(".", ",") for g in getiri_list],
                textposition="outside",
                cliponaxis=False,
            )
        ]
    )
    fig.update_layout(
        title="",
        xaxis_title="Fon",
        yaxis_title="Getiri (%)",
        hovermode="x",
        bargap=0.35,
    )
    return apply_chart_theme(fig, theme)


# ── Helper: TLREF ───────────────────────────────────────────────────
def _load_rf_for_period(tarih_series: pd.Series) -> pd.Series:
    try:
        tlref = TLREFScraper()
        try:
            tlref_all = tlref.from_zip()
        except Exception:
            tlref_all = tlref.from_csv()

        fon_tarihler = pd.to_datetime(tarih_series)
        min_t, max_t = fon_tarihler.min(), fon_tarihler.max()
        tlref_filtre = tlref_all[(tlref_all["date"] >= min_t) & (tlref_all["date"] <= max_t)].copy()
        if tlref_filtre.empty:
            return pd.Series(dtype=float)

        tlref_map = dict(zip(tlref_filtre["date"].dt.date, tlref_filtre["value"]))
        daily_list = []
        onceki = None
        carpim = 1.0
        for tarih in fon_tarihler:
            t = tarih.date() if hasattr(tarih, "date") else tarih
            deger = tlref_map.get(t)
            if deger is not None:
                daily_r = TLREFConverter.daily_compound(deger) / 100.0
                gap = 1 if onceki is None else max((t - onceki).days, 1)
                carpim *= (1.0 + daily_r) ** gap
            onceki = t
            daily_list.append(carpim)
        cum = pd.Series(daily_list, index=fon_tarihler)
        return cum.pct_change().fillna(0)
    except Exception as exc:
        logger.warning("TLREF yuklenemedi: %s", exc)
        return pd.Series(dtype=float)


# ── Helper: market benchmark ───────────────────────────────────────
def _load_market_for_category(fon_kodlari: list, fon_unvan_map: dict) -> pd.Series:
    gold_keywords = ["altin", "gumus", "kiymetli maden", "precious metal", "gold", "silver", "emtia"]
    use_atkap = any(
        any(kw in fon_unvan_map.get(k, "").lower() for kw in gold_keywords)
        for k in fon_kodlari
    )
    symbol = "ATKAP" if use_atkap else "FHISE"
    try:
        from config.benchmarks import get_benchmark_data

        end = date.today()
        start = end - timedelta(days=365 * 5)
        df = get_benchmark_data(symbol, start, end)
        if not df.empty:
            return pd.Series(df["fiyat"].values, index=pd.to_datetime(df["tarih"]), name=symbol)
    except Exception as exc:
        logger.warning("Market (%s) yuklenemedi: %s", symbol, exc)
    return pd.Series(dtype=float)


# ── Callback: favori toggle ──────────────────────────────────────────
@callback(
    Output("fav-store", "data"),
    Input({"type": "fb-fav", "index": ALL}, "n_clicks"),
    State("fav-store", "data"),
    prevent_initial_call=True,
)
def toggle_fav(n_clicks_list, fav_data):
    if not dash.callback_context.triggered_id:
        return fav_data
    kod = dash.callback_context.triggered_id["index"]
    favs = list(fav_data or [])
    if kod in favs:
        favs.remove(kod)
    else:
        favs.append(kod)
    return favs



