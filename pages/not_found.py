#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
404 — Sayfa bulunamadı.
"""

import dash
import dash_bootstrap_components as dbc
from dash import html

dash.register_page(__name__, path="/404", title="Sayfa bulunamadı · FAS", description="Aradığınız sayfa bulunamadı. Ana sayfaya dönün.", image="og-image.png")

layout = dbc.Container(
    [
        html.Div(
            [
                html.P("404", className="fas-empty-title"),
                html.H1("Sayfa bulunamadı"),
                html.P(
                    "Aradığınız sayfa taşınmış veya hiç var olmamış olabilir. "
                    "Ana sayfadan devam edebilirsiniz.",
                    className="fas-lead mb-4",
                ),
                dbc.Button(
                    [html.I(className="bi bi-arrow-left me-1"), "Ana sayfaya dön"],
                    href="/",
                    color="primary",
                ),
            ],
            className="fas-empty mt-4",
        )
    ],
    fluid=True,
    className="px-0 py-4",
)
