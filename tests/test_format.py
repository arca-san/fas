from components.format import format_metric, tr_number
from config.constants import (
    METRIC_ALPHA,
    METRIC_BETA,
    METRIC_INFORMATION_RATIO,
    METRIC_R_SQUARED,
    METRIC_SHARPE,
    METRIC_TREYNOR,
    METRIC_VOLATILITY,
)


def test_none_metric_renders_dash():
    """Olculemeyen metrik (None) 0,000 gibi degil, '–' olarak gosterilmeli."""
    for metric in (
        METRIC_SHARPE,
        METRIC_BETA,
        METRIC_TREYNOR,
        METRIC_ALPHA,
        METRIC_R_SQUARED,
        METRIC_INFORMATION_RATIO,
        METRIC_VOLATILITY,
    ):
        assert format_metric(metric, None) == "–"


def test_zero_metric_still_renders_number():
    assert format_metric(METRIC_BETA, 0.0) == "0,000"
    assert format_metric(METRIC_VOLATILITY, 0.0) == "%0,00"


def test_ratio_and_percent_formatting():
    assert format_metric(METRIC_SHARPE, 1.2345) == "1,234"
    assert format_metric(METRIC_VOLATILITY, 12.345) == "%12,35"


def test_tr_number_none_renders_dash():
    assert tr_number(None) == "–"
