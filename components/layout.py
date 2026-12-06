from datetime import datetime

import dash_bootstrap_components as dbc
from dash import html


def _brand() -> html.A:
    return html.A(
        [
            html.Img(
                src="/assets/logo-fas.svg",
                alt="",
                className="fas-brand-mark fas-logo-light",
            ),
            html.Img(
                src="/assets/logo-fas-white.svg",
                alt="",
                className="fas-brand-mark fas-logo-dark",
            ),
            html.Span("Fon Analiz Sistemi", className="fas-brand-text"),
        ],
        href="/",
        className="fas-brand",
    )


def create_header() -> html.Header:
    today = datetime.now().strftime("%d.%m.%Y")
    return html.Header(
        [
            html.Button(
                html.I(className="bi bi-list"),
                id="nav-toggle",
                className="fas-nav-toggle",
                n_clicks=0,
                **{"aria-label": "Menüyü aç", "aria-expanded": "false"},
            ),
            _brand(),
            html.Span(f"Veri: TEFAS · KAP · {today}", className="fas-header-meta"),
            html.Div(
                [
                    html.Button(
                        [
                            html.I(className="bi bi-moon-stars", id="theme-icon"),
                            html.Span("Karanlık", id="theme-label"),
                        ],
                        id="theme-toggle",
                        className="fas-theme-toggle",
                        n_clicks=0,
                        **{
                            "aria-label": "Karanlık görünüme geç",
                            "aria-pressed": "false",
                            "title": "Görünüm temasını değiştir",
                        },
                    ),
                ],
                className="fas-header-actions",
            ),
        ],
        className="fas-header",
    )


def _nav_links() -> list:
    return [
        html.Div(
            [
                html.P("Analiz", className="fas-sidebar-label"),
                dbc.Nav(
                    [
                        dbc.NavLink(
                            [html.I(className="bi bi-house"), "Ana Sayfa"],
                            href="/",
                            active="exact",
                        ),
                        dbc.NavLink(
                            [html.I(className="bi bi-search"), "Fon Bulucu"],
                            href="/fon-bulucu",
                            active="exact",
                        ),
                        dbc.NavLink(
                            [html.I(className="bi bi-briefcase"), "Portföy Analizi"],
                            href="/portfolio",
                            active="exact",
                        ),
                    ],
                    vertical=True,
                    className="fas-nav",
                ),
            ],
            className="fas-sidebar-group",
        ),
        html.Div(
            [
                html.P("Bilgi", className="fas-sidebar-label"),
                dbc.Nav(
                    [
                        dbc.NavLink(
                            [html.I(className="bi bi-journal-text"), "Metodoloji"],
                            href="/detayli-bilgi",
                            active="exact",
                        ),
                    ],
                    vertical=True,
                    className="fas-nav",
                ),
            ],
            className="fas-sidebar-group",
        ),
    ]


def create_sidebar() -> html.Div:
    return html.Div(_nav_links(), className="fas-sidebar")


def create_mobile_nav() -> dbc.Offcanvas:
    return dbc.Offcanvas(
        _nav_links(),
        id="nav-drawer",
        title="Menü",
        is_open=False,
        placement="start",
        className="fas-offcanvas",
        style={"width": "280px"},
    )


def create_footer() -> html.Footer:
    stamp = datetime.now().strftime("%d.%m.%Y %H:%M")
    year = datetime.now().year
    return html.Footer(
        html.Div(
            [
                html.Span([html.Strong("FAS"), f" © {year}"]),
                html.Span("Veri kaynakları: TEFAS, KAP, TLREF"),
                html.Span(f"Oturum: {stamp}"),
                html.Span("Yatırım tavsiyesi değildir."),
                html.A("Metodoloji", href="/detayli-bilgi"),
            ],
            className="fas-footer-inner",
        ),
        className="fas-footer",
    )


def create_navbar() -> html.Header:
    return create_header()
