#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Türkçe sayı ve metrik biçimlendirme yardımcıları.
"""

from config.constants import (
    METRIC_ANNUALIZED_RETURN,
    METRIC_CVAR,
    METRIC_DOWNSIDE_VOL,
    METRIC_MAX_DRAWDOWN,
    METRIC_TOTAL_RETURN,
    METRIC_VAR,
    METRIC_VOLATILITY,
)

PERCENT_METRICS = {
    METRIC_TOTAL_RETURN,
    METRIC_ANNUALIZED_RETURN,
    METRIC_VOLATILITY,
    METRIC_DOWNSIDE_VOL,
    METRIC_MAX_DRAWDOWN,
    METRIC_VAR,
    METRIC_CVAR,
}

RATIO_METRICS = {
    "Sharpe Oranı",
    "Sortino Oranı",
    "Treynor Oranı",
    "Alpha",
    "Beta",
    "Information Ratio",
    "R²",
}


def tr_number(value, digits: int = 2) -> str:
    if value is None or value == "-":
        return "–"
    try:
        text = f"{float(value):,.{digits}f}"
    except (TypeError, ValueError):
        return str(value)
    return text.replace(",", "X").replace(".", ",").replace("X", ".")


def format_metric(metric: str, value, digits: int | None = None) -> str:
    if value is None or value == "-":
        return "–"
    if digits is None:
        digits = 2 if metric in PERCENT_METRICS else 3
    text = tr_number(value, digits)
    if metric in PERCENT_METRICS:
        return f"%{text}"
    return text


def format_count(value) -> str:
    return tr_number(value, 0)
