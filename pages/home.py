#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ana Sayfa — Fon seçimi, benchmark, tarih aralığı ve analiz parametreleri.
"""

import json

import dash
from dash import html, dcc, callback, Output, Input, State, MATCH, ALL
import dash_bootstrap_components as dbc
import dash_mantine_components as dmc
from datetime import date, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd

from data.fetchers import _tefas_api
from data.fetchers.tefas_fetcher import TefasFetcher
from components.charts import create_price_chart, create_risk_return_scatter
from components.metrics import calculate_fund_metrics, select_fund_benchmark, calculate_mix_metrics, get_fund_benchmarks
from components.format import format_metric
from config.logger import get_logger
from config.benchmarks import benchmark_options as kyd_benchmark_options
from config.benchmarks import benchmark_koda_gore, all_benchmark_options, get_benchmark_data, BIST_KYD_ENDEXLER
from config.yahoo_benchmarks import YAHOO_BENCHMARKS
from config.settings import CALENDAR_ALIGN_METHOD
from tlref_scraper import TLREFScraper, TLREFConverter
import plotly.graph_objects as go

logger = get_logger(__name__)
dash.register_page(__name__, path="/", title="Fon Analizi · FAS", description="TEFAS fonlarını risk-getiri metrikleriyle analiz edin, kıyas ölçütleriyle karşılaştırın ve portföyünüzü değerlendirin.", image="og-image.png")

# Tüm fonları bir kez yükle (startup'da)
try:
    _ALL_FUNDS = _tefas_api.get_all_fonlar()
    logger.info("Tum fonlar yuklendi: %s adet", len(_ALL_FUNDS))
    if _ALL_FUNDS:
        logger.info("Ornek veri: %s", _ALL_FUNDS[0])
    # Tekrarlari temizle
    seen = set()
    _ALL_FUNDS_UNIQUE = []
    for f in _ALL_FUNDS:
        kod = f.get("fonKod")
        if kod and kod not in seen:
            seen.add(kod)
            _ALL_FUNDS_UNIQUE.append(f)
    _ALL_FUNDS = _ALL_FUNDS_UNIQUE
    logger.info("Tekrarsiz fon sayisi: %s", len(_ALL_FUNDS))
except Exception as exc:
    logger.warning("Fon listesi yuklenemedi: %s", exc)
    _ALL_FUNDS = []

_FUND_NAME_MAP = {f.get("fonKod"): f.get("unvan") for f in _ALL_FUNDS if f.get("fonKod")}

# Benchmark seçenekleri
_TLREF_OPTION = {"label": "TLREF (Risksiz Getiri)", "value": "TLREF"}

_BENCHMARK_OPTIONS = [_TLREF_OPTION] + all_benchmark_options()

# Lejant tooltip'i icin kod -> tam ad haritasi
_BENCHMARK_NAME_MAP = {e["kod"]: e["ad"] for e in BIST_KYD_ENDEXLER}
_BENCHMARK_NAME_MAP.update({e["kod"]: e["ad"] for e in YAHOO_BENCHMARKS})
_BENCHMARK_NAME_MAP["TLREF"] = "TLREF (Risksiz Getiri)"

# Varsayılan tarih aralığı: son 1 yıl
_DEFAULT_END = date.today()
_DEFAULT_START = _DEFAULT_END - timedelta(days=365)

# Mix Benchmark Modal
mix_modal = dbc.Modal(
    [
        dbc.ModalHeader(dbc.ModalTitle("Karma Kıyas Oluştur")),
        dbc.ModalBody([
            html.P("Kıyas ölçütleri için ağırlık atayın (toplam otomatik olarak %100’e normalize edilir):"),
            html.Div(id="mix-benchmark-inputs"),
            html.Hr(),
            html.Div(id="mix-weight-total", className="mt-2 fw-bold"),
        ]),
        dbc.ModalFooter([
            dbc.Button("Oluştur", id="create-mix-btn", color="primary", className="me-2"),
            dbc.Button("Tamam", id="tamam-mix-btn", color="success", className="me-2"),
            dbc.Button("İptal", id="cancel-mix-btn", color="secondary"),
        ]),
    ],
    id="mix-modal",
    size="md",
    is_open=False,
)

layout = dbc.Container(
    [
        html.Script(
            json.dumps(_BENCHMARK_NAME_MAP, ensure_ascii=False),
            id="benchmark-name-map",
            type="application/json",
        ),
        dcc.Store(id="mix-benchmark-store"),
        dcc.Store(id="auto-benchmarks-store"),
        dcc.Store(id="fav-store", storage_type="local"),
        html.Div(
            [
                html.H1("Fon Analizi"),
                html.P(
                    "TEFAS fonlarını seçin, kıyas ölçütlerinizi belirleyin ve risk-getiri "
                    "metriklerini tek ekranda karşılaştırın.",
                    className="fas-lead",
                ),
            ],
            className="fas-page-header",
        ),
        dbc.Row(
            [
                dbc.Col(
                    [
                        dbc.Card(
                            [
                                dbc.CardBody(
                                    [
                                        html.H2("Analiz kurulumu", className="fas-panel-title"),
                                        html.P(
                                            "Üç adımda fonlarınızı ve karşılaştırma ölçütlerinizi hazırlayın.",
                                            className="fas-panel-subtitle",
                                        ),
                                        html.Div(
                                            [
                                                html.Div(
                                                    [
                                                        html.Span("1", className="fas-step-num"),
                                                        html.H3("Fon", className="fas-step-title"),
                                                    ],
                                                    className="fas-step",
                                                ),
                                                dmc.MultiSelect(
                                                    id="fon-select",
                                                    label="Fon kodu veya ünvanı yazın",
                                                    placeholder="Fon seçin...",
                                                    searchable=True,
                                                    clearable=True,
                                                    data=[
                                                        {
                                                            "value": f.get("fonKod", ""),
                                                            "label": f"{f.get('fonKod', '')} - {f.get('unvan', '')}",
                                                        }
                                                        for f in _ALL_FUNDS
                                                        if f.get("fonKod")
                                                    ],
                                                ),
                                                html.Div(id="fav-section", className="mt-2"),
                                            ],
                                            className="fas-section",
                                        ),
                                        html.Div(
                                            [
                                                html.Div(
                                                    [
                                                        html.Span("2", className="fas-step-num"),
                                                        html.H3("Kıyas ölçütü", className="fas-step-title"),
                                                    ],
                                                    className="fas-step",
                                                ),
                                                dmc.MultiSelect(
                                                    id="benchmark-dropdown",
                                                    label="Kıyas ölçütü (benchmark)",
                                                    data=_BENCHMARK_OPTIONS,
                                                    placeholder="Kıyas seçin...",
                                                    searchable=True,
                                                    clearable=True,
                                                ),
                                                html.Div(id="auto-benchmark-notice", className="mt-2"),
                                                dbc.Button(
                                                    [
                                                        html.I(className="bi bi-layers"),
                                                        "Karma kıyas oluştur",
                                                    ],
                                                    id="open-mix-modal-btn",
                                                    color="secondary",
                                                    size="sm",
                                                    className="mt-3",
                                                ),
                                            ],
                                            className="fas-section",
                                        ),
                                        html.Div(
                                            [
                                                html.Div(
                                                    [
                                                        html.Span("3", className="fas-step-num"),
                                                        html.H3("Dönem", className="fas-step-title"),
                                                    ],
                                                    className="fas-step",
                                                ),
                                                html.Fieldset(
                                                    [
                                                        html.Legend("Tarih aralığı", id="tarih-araligi-label"),
                                                        dcc.DatePickerRange(
                                                            id="tarih-araligi",
                                                            start_date=_DEFAULT_START,
                                                            end_date=_DEFAULT_END,
                                                            display_format="DD.MM.YYYY",
                                                            month_format="MM.YYYY",
                                                            first_day_of_week=1,
                                                            minimum_nights=7,
                                                        ),
                                                    ],
                                                    className="fas-fieldset",
                                                ),
                                            ],
                                            className="fas-section",
                                        ),
                                    ]
                                )
                            ],
                            className="fas-panel h-100",
                        )
                    ],
                    xs=12,
                    lg=7,
                    xl=8,
                ),
                dbc.Col(
                    [
                        dbc.Card(
                            [
                                dbc.CardBody(
                                    [
                                        html.H2("Analiz özeti", className="fas-panel-title"),
                                        html.Div(id="analysis-summary"),
                                        dbc.Button(
                                            [html.I(className="bi bi-play-fill"), "Analiz Et"],
                                            id="analiz-btn",
                                            color="primary",
                                            className="w-100 mt-3 fas-cta",
                                        ),
                                        html.Div(
                                            id="analiz-status",
                                            className="fas-status mt-2",
                                            role="status",
                                            **{"aria-live": "polite"},
                                        ),
                                        html.Small(
                                            "Analiz genellikle 10–30 saniye sürer.",
                                            className="fas-help-text",
                                            id="tefas-uyari",
                                        ),
                                    ]
                                )
                            ],
                            className="fas-panel fas-summary",
                        )
                    ],
                    xs=12,
                    lg=5,
                    xl=4,
                ),
            ],
            className="g-4",
        ),
        html.Div(
            [
                html.I(className="bi bi-graph-up-arrow"),
                html.P("Henüz analiz yok", className="fas-empty-title"),
                html.P(
                    "Fon ve kıyas ölçütü seçip Analiz Et’e basın. Sonuçlar burada "
                    "getiri grafiği, metrik tablosu ve risk-getiri saçılımı olarak görünecek.",
                    className="fas-empty-text",
                ),
            ],
            id="empty-state",
            className="fas-empty mt-4",
        ),
        html.Div(
            id="grafik-alani",
            style={"display": "none"},
            className="mt-4",
            children=[
                html.H2("Sonuçlar", className="mb-3"),
                dbc.Card(
                    [
                        dbc.CardBody(
                            [
                                html.H3("Kümülatif getiri", className="fas-panel-title"),
                                html.P(
                                    "Seçilen dönemde fonların ve kıyas ölçütlerinin yüzde getirisi.",
                                    className="fas-panel-subtitle",
                                ),
                                html.Div(
                                    style={"height": "460px", "overflow": "hidden"},
                                    children=dcc.Loading(
                                        id="loading-chart",
                                        type="default",
                                        children=dcc.Graph(
                                            id="fiyat-grafigi",
                                            style={"height": "100%"},
                                            config={"displayModeBar": False, "responsive": False},
                                        ),
                                    ),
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
                                html.H3("Fon metrikleri", className="fas-panel-title"),
                                html.P(
                                    "Getiri, risk ve risk-ayarlı performans göstergeleri.",
                                    className="fas-panel-subtitle",
                                ),
                                dcc.Loading(
                                    id="loading-metrik",
                                    type="default",
                                    children=html.Div(id="metrik-tablosu"),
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
                                html.H3("Risk-getiri saçılımı", className="fas-panel-title"),
                                html.P(
                                    "Yatay eksende volatilite, dikey eksende yıllık getiri.",
                                    className="fas-panel-subtitle",
                                ),
                                html.Div(
                                    style={"height": "420px", "overflow": "hidden"},
                                    children=dcc.Loading(
                                        id="loading-scatter",
                                        type="default",
                                        children=dcc.Graph(
                                            id="risk-getiri-scatter",
                                            style={"height": "100%"},
                                            config={"displayModeBar": False, "responsive": False},
                                        ),
                                    ),
                                ),
                            ]
                        )
                    ],
                    className="fas-panel mb-4",
                ),
            ],
        ),
        mix_modal,
    ],
    fluid=True,
    className="px-0",
)


@callback(
    Output("analysis-summary", "children"),
    Input("fon-select", "value"),
    Input("benchmark-dropdown", "value"),
    Input("tarih-araligi", "start_date"),
    Input("tarih-araligi", "end_date"),
)
def update_analysis_summary(fon_kodlari, benchmarks, start_date, end_date):
    from datetime import datetime

    def format_date(value):
        if not value:
            return "–"
        try:
            return datetime.strptime(str(value)[:10], "%Y-%m-%d").strftime("%d.%m.%Y")
        except ValueError:
            return str(value)

    funds = len(fon_kodlari or [])
    benchmark_count = len(benchmarks or [])
    rows = [
        ("Fon", f"{funds} seçili"),
        ("Kıyas ölçütü", f"{benchmark_count} seçili"),
        ("Başlangıç", format_date(start_date)),
        ("Bitiş", format_date(end_date)),
    ]
    return [
        html.Div(
            [
                html.Span(label, className="fas-summary-key"),
                html.Span(value, className="fas-summary-value"),
            ],
            className="fas-summary-row",
        )
        for label, value in rows
    ]


# Kullanıcı yazdıkça otomatik uppercase yap
@callback(
    Output("fon-select", "searchValue"),
    Input("fon-select", "searchValue"),
    prevent_initial_call=True,
)
def uppercase_search(val):
    if val and val != val.upper():
        return val.upper()
    return val


@callback(
    Output("fiyat-grafigi", "figure"),
    Output("risk-getiri-scatter", "figure"),
    Output("grafik-alani", "style"),
    Output("empty-state", "style"),
    Output("analiz-status", "children"),
    Output("tefas-uyari", "style"),
    Output("metrik-tablosu", "children"),
    Output("auto-benchmarks-store", "data"),
    Input("analiz-btn", "n_clicks"),
    State("fon-select", "value"),
    State("benchmark-dropdown", "value"),
    State("tarih-araligi", "start_date"),
    State("tarih-araligi", "end_date"),
    State("mix-benchmark-store", "data"),
    State("theme-store", "data"),
    prevent_initial_call=True,
)
def run_analysis(
    n_clicks,
    fon_kodlari,
    benchmark,
    start_date,
    end_date,
    mix_data,
    theme,
):
    logger.debug("Analiz butonu: fon_kodlari=%s benchmark=%s", fon_kodlari, benchmark)
    fon_kodlari = [k.upper() for k in (fon_kodlari or [])]
    logger.info("FON KODLARI GELEN: %s (type: %s)", fon_kodlari, type(fon_kodlari))
    if not fon_kodlari:
        return (
            go.Figure(), go.Figure(), {"display": "none"}, {"display": "flex"},
            "Analiz için en az bir fon seçin.", {"display": "block"},
            html.Small("Henüz fon seçilmedi.", className="text-muted"), [],
        )

    try:
        from datetime import datetime
        bas = datetime.strptime(start_date, "%Y-%m-%d").date() if start_date else None
        bit = datetime.strptime(end_date, "%Y-%m-%d").date() if end_date else None

        fetcher = TefasFetcher()
        fund_dict = {}
        fund_kategoriler = {}
        hata_list = []

        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(fetcher.get_historical_data, f, bas, bit): f for f in fon_kodlari}
            for future in as_completed(futures):
                fon_kodu = futures[future]
                try:
                    df = future.result()
                    if not df.empty:
                        fund_dict[fon_kodu] = df
                        try:
                            info = _tefas_api.fon_anlik_bilgi(fon_kodu)
                            if info:
                                fund_kategoriler[fon_kodu] = info.get("fonKategori", "")
                        except Exception:
                            pass
                    else:
                        hata_list.append(f"{fon_kodu}: veri bulunamadı")
                except Exception as exc:
                    logger.warning("Veri cekme hatasi %s: %s", fon_kodu, exc)
                    hata_list.append(f"{fon_kodu}: veri alınamadı")

        if not fund_dict:
            message = " | ".join(hata_list) if hata_list else "Veri bulunamadı."
            return (
                go.Figure(), go.Figure(), {"display": "none"}, {"display": "flex"},
                message, {"display": "block"},
                html.Small("Metrik hesaplanamadı.", className="text-muted"), [],
            )

        status_parts = [f"{len(fund_dict)} fon · {min(len(d) for d in fund_dict.values())} gün"]
        try:
            son_tarih = max(pd.to_datetime(df["tarih"]).max() for df in fund_dict.values())
            status_parts.append(f"Veri: {son_tarih.strftime('%d.%m.%Y')}")
        except Exception:
            pass

        benchmark_dict = {}
        benchmark_list = benchmark if benchmark else []

        # Kullanıcı benchmark seçimi yükle
        for bm in benchmark_list:
            if bm == "TLREF":
                try:
                    tlref_scraper = TLREFScraper()
                    try:
                        tlref_all = tlref_scraper.from_zip()
                    except Exception:
                        tlref_all = tlref_scraper.from_csv()
                    tlref_map = dict(zip(tlref_all["date"].dt.date, tlref_all["value"]))

                    first_df = list(fund_dict.values())[0]

                    if "tarih" in first_df.columns and not first_df["tarih"].empty:
                        carpim = 1.0
                        risk_free_cum = []
                        onceki_tarih = None
                        son_bilinen = None

                        for tarih in first_df["tarih"]:
                            t = tarih.date() if hasattr(tarih, "date") else tarih
                            son_bilinen = tlref_map.get(t, son_bilinen)

                            if son_bilinen is not None:
                                daily_r = TLREFConverter.daily_compound(son_bilinen) / 100.0
                                if onceki_tarih is None:
                                    gap = 1
                                else:
                                    gap = (t - onceki_tarih).days
                                carpim *= (1.0 + daily_r) ** gap

                            risk_free_cum.append(carpim)
                            onceki_tarih = t

                        benchmark_dict["TLREF"] = pd.Series(
                            risk_free_cum, index=first_df["tarih"], name="TLREF"
                        ) * 100.0 - 100.0

                    tlref_filtre = tlref_all[
                        (tlref_all["date"].dt.date >= first_df["tarih"].iloc[0].date())
                        & (tlref_all["date"].dt.date <= first_df["tarih"].iloc[-1].date())
                    ]
                    if not tlref_filtre.empty:
                        min_t = tlref_filtre["value"].min()
                        max_t = tlref_filtre["value"].max()
                    else:
                        min_t = son_bilinen or 0
                        max_t = son_bilinen or 0

                    toplam_getiri = (risk_free_cum[-1] - 1.0) * 100.0 if risk_free_cum else 0
                    status_parts.append("TLREF yüklendi")
                    logger.info(
                        "TLREF yuklendi: %s kayit", len(tlref_all),
                    )
                except Exception as exc:
                    logger.warning("TLREF cekilemedi: %s", exc)
                    status_parts.append("TLREF alınamadı")

            else:
                try:
                    endeks_bilgi = benchmark_koda_gore(bm)
                    endeks_adi = endeks_bilgi["ad"] if endeks_bilgi else bm

                    kyd_df = get_benchmark_data(bm, bas, bit)

                    if kyd_df.empty or not fund_dict:
                        status_parts.append(f"{endeks_adi} boş")
                    else:
                        first_df = list(fund_dict.values())[0]
                        logger.info("KYD %s: %s kayit, tarih tipi: %s", bm, len(kyd_df), kyd_df["tarih"].dtype)
                        logger.info("FON first_df tarih tipi: %s, ilk: %s", first_df["tarih"].dtype, first_df["tarih"].iloc[0])

                        if "tarih" not in first_df.columns or first_df["tarih"].empty:
                            status_parts.append(f"{endeks_adi} boş")
                        else:
                            kyd_df = kyd_df.sort_values("tarih").reset_index(drop=True)

                            kyd_map = kyd_df.set_index("tarih")["fiyat"]
                            hizali = kyd_map.reindex(first_df["tarih"]).ffill()
                            logger.info("hizali: %s/%s deger, ilk: %s, NaN: %s", 
                                hizali.notna().sum(), len(hizali), hizali.iloc[0], hizali.isna().sum())

                            if hizali.dropna().empty:
                                status_parts.append(f"{endeks_adi} eşleşmedi")
                            else:
                                ilk_fiyat = float(hizali.dropna().iloc[0])
                                logger.info("ilk_fiyat: %.4f", ilk_fiyat)
                                
                                getiri = (hizali.astype(float) / ilk_fiyat - 1.0) * 100.0
                                
                                benchmark_dict[bm] = pd.Series(
                                    getiri.values,
                                    index=first_df["tarih"].values,
                                    name=endeks_adi,
                                )
                                logger.info("BM dict olustu: %s, len=%s, ilk=%.4f, NaN=%s", 
                                    bm, len(benchmark_dict[bm]), benchmark_dict[bm].iloc[0], benchmark_dict[bm].isna().sum())
                                status_parts.append(f"{endeks_adi} yüklendi")

                            logger.info(
                                "KYD benchmark yuklendi: %s (%s kayit)", bm, len(kyd_df)
                            )
                except Exception as exc:
                    logger.warning("KYD benchmark cekilemedi (%s): %s", bm, exc)
                    status_parts.append(f"{bm} alınamadı")

        # Fon benchmarklarını yükle ve karışım hesapla
        fon_benchmark_series = {}
        fon_benchmark_sources = {}
        fon_benchmark_details = {}
        auto_bm_codes_set = set()
        
        for fon_kodu in fund_dict:
            kategori = fund_kategoriler.get(fon_kodu, "")
            bm_result = get_fund_benchmarks(fon_kodu, kategori)
            fon_benchmark_sources[fon_kodu] = bm_result["source"]
            
            benchmarks = bm_result["benchmarks"]
            fon_benchmark_details[fon_kodu] = benchmarks
            if benchmarks:
                for bm_info in benchmarks:
                    auto_bm_codes_set.add(bm_info["kod"])
                tarihler = fund_dict[fon_kodu]["tarih"]
                mix_cum = pd.Series(0.0, index=tarihler, dtype=float)
                
                for bm_info in benchmarks:
                    bm_kod = bm_info["kod"]
                    agirlik = bm_info["agirlik"]
                    
                    if bm_kod not in benchmark_dict:
                        try:
                            kyd_df = get_benchmark_data(bm_kod, bas, bit)
                            if not kyd_df.empty:
                                kyd_df = kyd_df.sort_values("tarih").reset_index(drop=True)
                                kyd_map = kyd_df.set_index("tarih")["fiyat"]
                                hizali = kyd_map.reindex(tarihler).ffill()
                                
                                if not hizali.dropna().empty:
                                    ilk_fiyat = float(hizali.dropna().iloc[0])
                                    getiri = (hizali.astype(float) / ilk_fiyat - 1.0) * 100.0
                                    benchmark_dict[bm_kod] = pd.Series(
                                        getiri.values,
                                        index=tarihler.values,
                                        name=bm_kod,
                                    )
                        except Exception as exc:
                            logger.warning("Fon benchmark yüklenemedi (%s): %s", bm_kod, exc)
                            continue
                    
                    if bm_kod in benchmark_dict:
                        bm_series = benchmark_dict[bm_kod]
                        bm_aligned = bm_series.reindex(tarihler).ffill()
                        mix_cum += bm_aligned * agirlik
                
                mix_name = f"{fon_kodu} Karma Kıyas"
                fon_benchmark_series[fon_kodu] = mix_cum.rename(mix_name)

        # Kullanıcı mix benchmark hesaplama
        user_mix_series = None
        user_mix_name = None
        if mix_data and mix_data.get("benchmarks"):
            mix_weights = mix_data["benchmarks"]
            user_mix_name = mix_data.get("name", "Karma Kıyas")
            
            first_df = list(fund_dict.values())[0]
            tarihler = first_df["tarih"]
            
            mix_cum = pd.Series(0.0, index=tarihler, dtype=float)
            
            for bm_kod, weight in mix_weights.items():
                if bm_kod in benchmark_dict:
                    bm_series = benchmark_dict[bm_kod]
                    bm_aligned = bm_series.reindex(tarihler).ffill()
                    mix_cum += bm_aligned * weight
            
            user_mix_series = mix_cum.rename(user_mix_name)

        all_mix_series = {}
        all_mix_names = {}
        for fon_kodu, series in fon_benchmark_series.items():
            all_mix_series[fon_kodu] = series
            all_mix_names[fon_kodu] = series.name
        if user_mix_series is not None:
            all_mix_series["user_mix"] = user_mix_series
            all_mix_names["user_mix"] = user_mix_name

        fon_benchmark_correlations = {}
        for fon_kodu, mix_series in fon_benchmark_series.items():
            if fon_kodu not in fund_dict:
                continue
            fund_df = fund_dict[fon_kodu].sort_values("tarih")
            fund_returns = fund_df["fiyat"].pct_change().dropna()
            mix_returns = mix_series.pct_change().dropna()
            common_idx = fund_returns.index.intersection(mix_returns.index)
            if len(common_idx) > 2:
                corr = fund_returns.loc[common_idx].corr(mix_returns.loc[common_idx])
                fon_benchmark_correlations[fon_kodu] = round(corr, 4) if not pd.isna(corr) else None

        metrik_html, tooltip_metrics = _build_metrics_table(
            fund_dict,
            mix_series=all_mix_series.get("user_mix"),
            mix_name=all_mix_names.get("user_mix"),
            fon_benchmark_series=fon_benchmark_series,
            fon_benchmark_sources=fon_benchmark_sources,
            fon_benchmark_correlations=fon_benchmark_correlations,
            fon_benchmark_details=fon_benchmark_details,
        )

        chart_mix = None
        if user_mix_series is not None:
            chart_mix = {"name": user_mix_name, "series": user_mix_series}
        elif fon_benchmark_series:
            first_fon = list(fon_benchmark_series.keys())[0]
            chart_mix = {"name": fon_benchmark_series[first_fon].name, "series": fon_benchmark_series[first_fon]}

        fig = create_price_chart(
            fund_dict=fund_dict,
            benchmark_dict=benchmark_dict,
            title="",
            metrics=tooltip_metrics,
            mix_benchmark=chart_mix,
            correlations=fon_benchmark_correlations,
            theme=theme,
            fund_names=_FUND_NAME_MAP,
        )
        auto_bm_codes = list(auto_bm_codes_set)

        scatter_fig = create_risk_return_scatter(tooltip_metrics, title="", theme=theme)

        return (
            fig, scatter_fig, {"display": "block"}, {"display": "none"},
            " · ".join(status_parts), {"display": "none"}, metrik_html, auto_bm_codes,
        )
    except Exception as exc:
        logger.exception("Analiz hatasi")
        return (
            go.Figure(), go.Figure(), {"display": "none"}, {"display": "flex"},
            "Veriye ulaşılamadı. TEFAS yanıt vermiyor olabilir; birkaç dakika sonra yeniden deneyin.",
            {"display": "block"},
            html.Small("Analiz tamamlanamadı.", className="text-danger"), [],
        )


def _build_metrics_table(fund_dict: dict, mix_series: pd.Series = None, mix_name: str = None, fon_benchmark_series: dict = None, fon_benchmark_sources: dict = None, fon_benchmark_correlations: dict = None, fon_benchmark_details: dict = None):
    """Fon metriklerini tablo olarak olustur."""
    from config.constants import (
        METRIC_TOTAL_RETURN,
        METRIC_ANNUALIZED_RETURN,
        METRIC_VOLATILITY,
        METRIC_DOWNSIDE_VOL,
        METRIC_SHARPE,
        METRIC_SORTINO,
        METRIC_BETA,
        METRIC_TREYNOR,
        METRIC_ALPHA,
        METRIC_INFORMATION_RATIO,
    )

    # Fon unvanlarini bul
    fon_unvan_map = {}
    for f in _ALL_FUNDS:
        fon_unvan_map[f.get("fonKod", "").upper()] = f.get("unvan", "")

    # Risksiz getiri - GUNLUK GETIRI olarak (cumulative degil!)
    rf_daily_returns = pd.Series(dtype=float)
    try:
        tlref_scraper = TLREFScraper()
        try:
            tlref_all = tlref_scraper.from_zip()
        except Exception:
            tlref_all = tlref_scraper.from_csv()

        first_df = list(fund_dict.values())[0]
        fon_tarihler = pd.to_datetime(first_df["tarih"])
        min_t, max_t = fon_tarihler.min(), fon_tarihler.max()

        # Fon tarih araligindaki TLREF verileri
        tlref_filtre = tlref_all[
            (tlref_all["date"] >= min_t) & (tlref_all["date"] <= max_t)
        ].copy()

        if not tlref_filtre.empty:
            # Her gun icin gunluk bilesik getiriyi hesapla
            tlref_map = dict(zip(tlref_filtre["date"].dt.date, tlref_filtre["value"]))

            daily_rf_list = []
            onceki_tarih = None
            carpim = 1.0

            for tarih in fon_tarihler:
                t = tarih.date() if hasattr(tarih, "date") else tarih
                deger = tlref_map.get(t)

                if deger is not None:
                    daily_r = TLREFConverter.daily_compound(deger) / 100.0
                    if onceki_tarih is None:
                        gap = 1
                    else:
                        gap = max((t - onceki_tarih).days, 1)
                    carpim *= (1.0 + daily_r) ** gap

                onceki_tarih = t
                daily_rf_list.append(carpim)

            # Kumulatif seriyi gunluk getirilere cevir
            cum_series = pd.Series(daily_rf_list, index=fon_tarihler)
            rf_daily_returns = cum_series.pct_change().fillna(0)
    except Exception as exc:
        logger.warning("TLRF metrik icin alınamadı: %s", exc)

    # Market benchmark (FHISE veya altin fonlari icin ATKAP)
    market_prices = pd.Series(dtype=float)
    try:
        end = date.today()
        start = end - timedelta(days=365 * 5)
        market_df = get_benchmark_data("FHISE", start, end)
        if not market_df.empty:
            market_prices = pd.Series(
                market_df["fiyat"].values,
                index=pd.to_datetime(market_df["tarih"]),
                name="FHISE",
            )
    except Exception as exc:
        logger.warning("FHISE metrik icin alınamadı: %s", exc)

    metrics = calculate_fund_metrics(fund_dict, rf_daily_returns, market_prices)

    # Mix benchmark metriklerini ekle
    if mix_series is not None and mix_name:
        try:
            mix_metrics = calculate_mix_metrics(mix_series, rf_daily_returns, market_prices, mix_name)
            if mix_metrics:
                metrics[mix_name] = mix_metrics
        except Exception as exc:
            logger.warning("Mix benchmark metrikleri hesaplanamadi: %s", exc)

    if not metrics:
        return html.Small("Metrik hesaplanamadi", className="text-muted"), {}

    # Benchmark bildirimleri
    notifications = []
    if fon_benchmark_series:
        for fon_kodu, series in fon_benchmark_series.items():
            source = fon_benchmark_sources.get(fon_kodu, "mapping") if fon_benchmark_sources else "mapping"
            
            kategori = ""
            for f in _ALL_FUNDS:
                if f.get("fonKod", "").upper() == fon_kodu:
                    try:
                        info = _tefas_api.fon_anlik_bilgi(fon_kodu)
                        if info:
                            kategori = info.get("fonKategori", "")
                    except Exception:
                        pass
                    break
            
            # Benchmark detaylarını çıkar (KAP'tan gelen gerçek bileşim)
            bm_details = []
            ikame_details = []
            actual = (fon_benchmark_details or {}).get(fon_kodu) or []
            if actual:
                for bm in actual:
                    bm_details.append(f"{bm['kod']} (%{bm['agirlik']*100:.0f})")
                    if bm.get("ad") and bm.get("eslesme") in ("alias", "keyword"):
                        ikame_details.append(f"{bm['ad']} → {bm['kod']}")
            else:
                from config.benchmark_mapping import get_fallback_benchmarks
                mapping = get_fallback_benchmarks(kategori)
                for kod, agirlik in mapping.items():
                    bm_info = benchmark_koda_gore(kod)
                    ad = bm_info["ad"] if bm_info else kod
                    bm_details.append(f"{ad} (%{agirlik*100:.0f})")
            
            # Kaynaga gore alert rengi ve mesaji
            if source == "kap_cache":
                color = "success"
                source_msg = "KAP.org.tr önbelleğinden okundu (24 saat geçerli)."
                extra_msg = ""
            elif source == "kap_scraping":
                color = "success"
                source_msg = "KAP.org.tr üzerinden canlı çekildi."
                extra_msg = ""
            else:
                color = "info"
                source_msg = f"Fon türüne göre atandı ({kategori})."
                extra_msg = html.Small(
                    "KAP taraması başarısız oldu; kategori bazlı eşleme kullanıldı.",
                    className="text-warning d-block mt-1",
                )

            if ikame_details:
                ikame_msg = html.Small(
                    "İkame endeks: " + " · ".join(ikame_details),
                    className="text-muted d-block mt-1",
                )
            else:
                ikame_msg = None

            notifications.append(
                dbc.Alert(
                    [
                        html.I(className="bi bi-info-circle me-2"),
                        html.Strong(f"{fon_kodu} karma kıyası: "),
                        html.Br(),
                        html.Small(" + ".join(bm_details)),
                        html.Br(),
                        html.Small(f"Kaynak: {source_msg}", className="text-muted"),
                    ] + ([extra_msg] if extra_msg else []) + ([ikame_msg] if ikame_msg else []),
                    color=color,
                    dismissable=True,
                    className="mb-2 py-2",
                    style={"fontSize": "0.9em"},
                )
            )

    metrik_keys = [
        METRIC_TOTAL_RETURN,
        METRIC_ANNUALIZED_RETURN,
        METRIC_VOLATILITY,
        METRIC_SHARPE,
        METRIC_SORTINO,
        METRIC_ALPHA,
        METRIC_INFORMATION_RATIO,
    ]

    # Tablo basliklari
    from config.constants import METRIC_DESCRIPTIONS

    headers = [html.Th("Fon", scope="col")]
    tooltip_components = []
    for k_idx, mk in enumerate(metrik_keys):
        desc = METRIC_DESCRIPTIONS.get(mk, "")
        header_id = f"metric-header-{k_idx}"
        if desc:
            headers.append(
                html.Th([
                    mk,
                    html.Button(
                        html.I(className="bi bi-question-circle"),
                        id=header_id,
                        className="fas-help ms-1",
                        **{"aria-label": f"{mk} açıklaması"},
                    ),
                ], scope="col")
            )
            tooltip_components.append(
                dbc.Tooltip(desc, target=header_id, placement="top", trigger="hover focus")
            )
        else:
            headers.append(html.Th(mk, scope="col"))

    corr_header_id = "metric-header-corr"
    headers.append(
        html.Th([
            "BM Korelasyon",
            html.Button(
                html.I(className="bi bi-question-circle"),
                id=corr_header_id,
                className="fas-help ms-1",
                **{"aria-label": "Benchmark korelasyonu açıklaması"},
            ),
        ], scope="col")
    )
    tooltip_components.append(
        dbc.Tooltip(
            "Fon ile kendi benchmark mix'i arasındaki korelasyon (1'e yakın = yüksek uyum).",
            target=corr_header_id,
            placement="top",
            trigger="hover focus",
        )
    )

    rows = []
    for fon_kodu, m in metrics.items():
        if fon_kodu in fon_unvan_map:
            label = html.Strong(fon_kodu)
        else:
            label = html.Span(fon_kodu, className="fw-semibold")
        cells = [html.Th(label, scope="row")]
        for k in metrik_keys:
            value = format_metric(k, m.get(k))
            cells.append(html.Td(value, className="fas-num"))
        corr_val = fon_benchmark_correlations.get(fon_kodu) if fon_benchmark_correlations else None
        if corr_val is None:
            cells.append(html.Td("–", className="fas-num"))
        else:
            if corr_val >= 0.9:
                corr_class = "fas-value-good"
            elif corr_val >= 0.7:
                corr_class = "fas-value-warn"
            else:
                corr_class = "fas-value-bad"
            cells.append(
                html.Td(
                    html.Span(f"{corr_val:.4f}".replace(".", ","), className=corr_class),
                    className="fas-num",
                )
            )
        rows.append(html.Tr(cells))

    table_container = html.Div(
        notifications + [
            html.Div(
                dbc.Table(
                    [
                        html.Caption("Fon metrikleri", className="visually-hidden"),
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
                    html.I(className="bi bi-info-circle"),
                    "Oranlar 3, yüzdeler 2 ondalıkla gösterilir. Eksik veri “–” ile işaretlenir.",
                ],
                className="fas-table-note",
            ),
        ] + tooltip_components
    )
    return table_container, metrics


@callback(
    Output("mix-modal", "is_open"),
    Input("open-mix-modal-btn", "n_clicks"),
    Input("cancel-mix-btn", "n_clicks"),
    Input("tamam-mix-btn", "n_clicks"),
    State("mix-modal", "is_open"),
    prevent_initial_call=True,
)
def toggle_mix_modal(open_click, cancel_click, tamam_click, is_open):
    if dash.callback_context.triggered_id == "open-mix-modal-btn":
        return True
    return False


@callback(
    Output("mix-benchmark-inputs", "children"),
    Input("open-mix-modal-btn", "n_clicks"),
    State("benchmark-dropdown", "value"),
    prevent_initial_call=True,
)
def build_mix_inputs(open_click, selected_benchmarks):
    if not selected_benchmarks or len(selected_benchmarks) < 2:
        return html.P("En az 2 benchmark seçmelisiniz.", className="text-danger")
    
    inputs = []
    for bm in selected_benchmarks:
        bm_info = benchmark_koda_gore(bm)
        label = bm_info["ad"] if bm_info else bm
        inputs.append(
            dbc.Row(
                [
                    dbc.Col(html.Label(label, className="fw-bold"), xs=8),
                    dbc.Col(
                        dbc.Input(
                            id={"type": "mix-weight-input", "index": bm},
                            type="number",
                            placeholder="%",
                            min=0,
                            max=100,
                            step=1,
                            className="w-100",
                        ),
                        xs=4,
                    ),
                ],
                className="mb-2 align-items-center",
            )
        )
    return inputs


@callback(
    Output("mix-weight-total", "children"),
    Input({"type": "mix-weight-input", "index": ALL}, "value"),
    prevent_initial_call=True,
)
def update_weight_total(weight_values):
    total = sum(v for v in weight_values if v is not None)
    return html.Span(f"Toplam: {total:.0f}%", className="text-muted")


@callback(
    Output({"type": "mix-weight-input", "index": ALL}, "value"),
    Input("create-mix-btn", "n_clicks"),
    State({"type": "mix-weight-input", "index": ALL}, "value"),
    prevent_initial_call=True,
)
def normalize_mix_weights(n_clicks, weight_values):
    """Oluştur'a basinca agirliklari normalize edip yuzde olarak kutulara yaz."""
    if not n_clicks or not weight_values:
        return dash.no_update

    values = []
    for v in weight_values:
        try:
            values.append(max(float(v), 0.0) if v is not None else 0.0)
        except (TypeError, ValueError):
            values.append(0.0)

    total = sum(values)
    if total > 0:
        normalized = [v / total * 100.0 for v in values]
    else:
        normalized = [100.0 / len(values)] * len(values)

    return [round(v, 2) for v in normalized]


@callback(
    Output("mix-benchmark-store", "data"),
    Input("tamam-mix-btn", "n_clicks"),
    State("benchmark-dropdown", "value"),
    State({"type": "mix-weight-input", "index": ALL}, "value"),
    State({"type": "mix-weight-input", "index": ALL}, "id"),
    prevent_initial_call=True,
)
def create_mix_benchmark(create_click, selected_benchmarks, weight_values, weight_ids):
    if not create_click or not selected_benchmarks:
        return None

    raw = {}
    for i, input_id in enumerate(weight_ids):
        bm = input_id["index"]
        w = weight_values[i] if i < len(weight_values) else None
        try:
            w = float(w) if w is not None else 0.0
        except (TypeError, ValueError):
            w = 0.0
        raw[bm] = max(w, 0.0)

    if not raw:
        return None

    total = sum(raw.values())
    if total > 0:
        normalized = {bm: w / total for bm, w in raw.items() if w > 0}
    else:
        # Tum agirliklar 0 ise esit dagitim yap
        n = len(raw)
        normalized = {bm: 1.0 / n for bm in raw}

    mix_parts = [f"%{w*100:.0f} {bm}" for bm, w in normalized.items()]
    mix_name = f"Özel kıyas ({' + '.join(mix_parts)})"

    return {
        "benchmarks": normalized,
        "name": mix_name,
    }


@callback(
    Output("benchmark-dropdown", "value"),
    Output("auto-benchmark-notice", "children"),
    Input("auto-benchmarks-store", "data"),
    State("benchmark-dropdown", "value"),
    prevent_initial_call=True,
)
def update_benchmark_with_auto(auto_bm_codes, current_value):
    """Auto-benchmark kodlarini dropdown'a ekle (sadece ilk yuklemede)."""
    if not auto_bm_codes:
        return dash.no_update, dash.no_update

    current = current_value or []
    has_auto = any(c in current for c in auto_bm_codes)
    if has_auto:
        return dash.no_update, dash.no_update

    merged = list(current) + list(auto_bm_codes)

    parts = []
    for code in auto_bm_codes:
        full = _BENCHMARK_NAME_MAP.get(code)
        parts.append(f"{code} ({full})" if full else code)

    notice = dbc.Alert(
        [
            html.I(className="bi bi-info-circle me-2"),
            html.Span("Otomatik kıyas ölçütü eklendi: "),
            html.Span(", ".join(parts), className="fw-semibold"),
        ],
        color="info",
        dismissable=True,
        className="py-2 mb-0 small",
    )
    return merged, notice


# ── Callback: favorileri goster ──────────────────────────────────────
@callback(
    Output("fav-section", "children"),
    Input("fav-store", "data"),
)
def show_favorites(fav_data):
    favs = fav_data or []
    if not favs:
        return html.Div()
    badges = []
    for kod in favs:
        badges.append(
            html.Button(
                [html.I(className="bi bi-star-fill me-1"), kod],
                id={"type": "fav-badge", "index": kod},
                className="fas-chip active me-1 mb-1",
                n_clicks=0,
                **{"aria-label": f"{kod} fonunu seçime ekle"},
            )
        )
    return html.Div([
        html.Small(
            [html.I(className="bi bi-star me-1"), "Favoriler"],
            className="text-muted me-2",
        ),
        *badges,
    ], className="mb-2 d-flex flex-wrap align-items-center")


@callback(
    Output("fon-select", "value"),
    Input({"type": "fav-badge", "index": ALL}, "n_clicks"),
    State("fon-select", "value"),
    prevent_initial_call=True,
)
def add_fav_to_selector(n_clicks_list, current_value):
    if not dash.callback_context.triggered_id:
        return dash.no_update
    kod = dash.callback_context.triggered_id["index"]
    current = list(current_value or [])
    if kod not in current:
        current.append(kod)
    return current
