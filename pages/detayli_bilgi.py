#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Metodoloji — Fon Bulucu metodolojisi ve metrik açıklamaları.
"""

import dash
import dash_bootstrap_components as dbc
from dash import html

dash.register_page(__name__, path="/detayli-bilgi", title="Metodoloji · FAS", description="Fon Bulucu metodolojisi, metrik tanımları, veri kaynakları ve yorumlama rehberi.", image="og-image.png")

METRICS = [
    (
        "Sharpe Oranı",
        "Risksiz getiri üzerindeki fazla getirinin birim risk başına değeri. "
        "Yüksek Sharpe, daha iyi risk-ayarlı getiri anlamına gelir.",
        "up",
        "Yüksek iyi",
    ),
    (
        "Alpha",
        "Fon yöneticisinin kıyas ölçütüne kıyasla yarattığı ek getiri. "
        "Pozitif Alpha, yöneticinin piyasanın üzerinde getiri sağladığını gösterir.",
        "up",
        "Yüksek iyi",
    ),
    (
        "Information Ratio",
        "Aktif getirinin (fon eksi kıyas) tutarlılığını ölçer. "
        "Yüksek oran, yöneticinin istikrarlı biçimde fazla getiri ürettiğini gösterir.",
        "up",
        "Yüksek iyi",
    ),
    (
        "Sortino Oranı",
        "Sharpe’a benzer; ancak yalnızca aşağı yönlü volatiliteyi risk kabul eder. "
        "Yüksek Sortino, daha iyi düşüş koruması anlamına gelir.",
        "up",
        "Yüksek iyi",
    ),
    (
        "Volatilite (Yıllık)",
        "Getirilerin yıllık standart sapması. Fonun ne kadar dalgalandığını gösterir.",
        "down",
        "Düşük iyi",
    ),
    (
        "Maksimum Düşüş",
        "Belirli dönemdeki en yüksek değerden en düşük değere olan düşüş. "
        "Fonun tarihindeki en büyük kaybı gösterir.",
        "down",
        "Düşük iyi",
    ),
    (
        "Yıllıklandırılmış Getiri",
        "Seçilen dönemdeki getirinin yıllık bazda ifade edilmiş hâli.",
        "up",
        "Yüksek iyi",
    ),
]


def _direction(direction: str, label: str) -> html.Span:
    icon = "bi-arrow-up-right" if direction == "up" else "bi-arrow-down-right"
    return html.Span(
        [html.I(className=f"bi {icon} me-1"), label],
        className="fas-direction",
    )


def _metric_rows():
    rows = []
    for name, description, direction, label in METRICS:
        rows.append(html.Dt(name))
        rows.append(
            html.Dd(
                [
                    html.Span(description),
                    html.Br(),
                    _direction(direction, label),
                ]
            )
        )
    return rows


toc = html.Nav(
    [
        html.P("İçindekiler", className="fas-toc-title"),
        html.A("Fon Bulucu nedir?", href="#fon-bulucu-nedir"),
        html.A("Kullanım", href="#kullanim"),
        html.A("Metrikler", href="#metrikler"),
        html.A("Yönetici başarısı", href="#yonetici-basarisi"),
        html.A("Veri kaynağı", href="#veri-kaynagi"),
    ],
    className="fas-toc",
    **{"aria-label": "Sayfa içi gezinme"},
)

layout = dbc.Container(
    [
        html.Div(
            [
                html.H1("Metodoloji"),
                html.P(
                    "Fon Bulucu’nun hangi verileri kullandığını, metrikleri nasıl "
                    "hesapladığını ve sonuçları nasıl yorumlayacağınızı açıklar.",
                    className="fas-lead",
                ),
            ],
            className="fas-page-header",
        ),
        dbc.Row(
            [
                dbc.Col(toc, lg=3, xl=2),
                dbc.Col(
                    html.Div(
                        [
                            html.Section(
                                [
                                    html.H2("Fon Bulucu nedir?", id="fon-bulucu-nedir"),
                                    html.P(
                                        "Fon Bulucu, TEFAS’ta yer alan fonları kategorilerine ve "
                                        "belirlediğiniz vadeye göre filtreleyerek en yüksek getirili "
                                        "10 fonu listeler. Bu fonların yönetici başarısını gösteren "
                                        "metriklerini karşılaştırarak kendi yatırım kararınızı "
                                        "vermenize yardımcı olur."
                                    ),
                                ]
                            ),
                            html.Section(
                                [
                                    html.H2("Kullanım", id="kullanim"),
                                    html.Ol(
                                        [
                                            html.Li("Kategori seçin (ör. Hisse Senedi, Borçlanma Araçları, Karma)."),
                                            html.Li("Vadeyi belirleyin (1 Ay – 5 Yıl)."),
                                            html.Li("“Fonları Bul” düğmesine basın."),
                                            html.Li("Sıralanan fonları metriklerine göre inceleyin."),
                                        ]
                                    ),
                                ]
                            ),
                            html.Section(
                                [
                                    html.H2("Metrikler", id="metrikler"),
                                    html.Dl(_metric_rows(), className="fas-definition-list"),
                                ]
                            ),
                            html.Section(
                                [
                                    html.H2("Yönetici başarısı", id="yonetici-basarisi"),
                                    html.P(
                                        "Fon yöneticisinin doğrudan başarısını değerlendirmek için "
                                        "öncelikle Alpha ve Information Ratio metriklerine odaklanmanız "
                                        "önerilir:"
                                    ),
                                    html.Ul(
                                        [
                                            html.Li(
                                                [
                                                    html.B("Alpha: "),
                                                    "Yönetici kıyas ölçütünü geçebilmiş mi?",
                                                ]
                                            ),
                                            html.Li(
                                                [
                                                    html.B("Information Ratio: "),
                                                    "Bu başarı tutarlı mı?",
                                                ]
                                            ),
                                            html.Li(
                                                [
                                                    html.B("Sharpe: "),
                                                    "Risk birimi başına getiri ne kadar?",
                                                ]
                                            ),
                                            html.Li(
                                                [
                                                    html.B("Sortino: "),
                                                    "Düşüş riskine karşı koruma ne düzeyde?",
                                                ]
                                            ),
                                        ]
                                    ),
                                    html.P(
                                        "Tek bir metriğe odaklanmak yerine tüm metrikleri birlikte "
                                        "değerlendirmek daha sağlıklı bir karar vermenizi sağlar."
                                    ),
                                ]
                            ),
                            html.Section(
                                [
                                    html.H2("Veri kaynağı ve güncellik", id="veri-kaynagi"),
                                    html.P(
                                        "Fon fiyatları TEFAS’tan, kıyas ölçütleri KAP ve TEFAS "
                                        "kaynaklarından, risksiz getiri TLREF verisinden alınır. "
                                        "Veriler önbelleğe alınabilir; analiz sonuçları her zaman "
                                        "seçilen tarih aralığına ve mevcut veri kapsamına bağlıdır."
                                    ),
                                    html.Ul(
                                        [
                                            html.Li("Fon fiyatları: TEFAS birim pay değerleri."),
                                            html.Li("Kıyas ölçütleri: KAP ve TEFAS endeks verileri."),
                                            html.Li("Risksiz getiri: TLREF günlük bileşik getiri."),
                                        ]
                                    ),
                                    html.P(
                                        "Bu uygulama yatırım tavsiyesi vermez; geçmiş performans "
                                        "gelecek getiriyi garanti etmez.",
                                        className="fas-help-text",
                                    ),
                                ]
                            ),
                            html.A(
                                [html.I(className="bi bi-arrow-left me-1"), "Fon Bulucu’ya dön"],
                                href="/fon-bulucu",
                                className="btn btn-secondary mt-3",
                            ),
                        ],
                        className="fas-prose",
                    ),
                    lg=9,
                    xl=10,
                ),
            ],
            className="g-4",
        ),
    ],
    fluid=True,
    className="px-0",
)
