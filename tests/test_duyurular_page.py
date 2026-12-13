# -*- coding: utf-8 -*-
"""pages/duyurular.py regresyon testleri.

Sayfa yerel bir ``dcc.Location(id="url")`` tanımlamamalı (index.py'deki kabuk
ile çakışır) ve callback ilk yüklemede de çalışmalıdır: doğrudan /duyurular
ziyaretinde pathname değişmediği için ``prevent_initial_call=True`` listeyi
boş bırakıyordu.
"""

import dash
import pytest
from dash import dcc
from dash._callback import GLOBAL_CALLBACK_LIST


@pytest.fixture
def duyurular_module():
    if not dash.page_registry.get("pages.duyurular"):
        # pages_folder="" : diger sayfalari (ag cagrilari iceren modulleri) import etme
        dash.Dash(__name__, use_pages=True, pages_folder="")
    return pytest.importorskip("pages.duyurular")


def _find_location_ids(component):
    ids = []
    if isinstance(component, dcc.Location):
        ids.append(component.id)
    children = getattr(component, "children", None)
    if isinstance(children, (list, tuple)):
        for child in children:
            ids.extend(_find_location_ids(child))
    elif children is not None:
        ids.extend(_find_location_ids(children))
    return ids


def test_layout_does_not_redeclare_url_location(duyurular_module):
    assert "url" not in _find_location_ids(duyurular_module.layout)


def test_duyurular_callback_runs_on_initial_call(duyurular_module):
    specs = [
        spec for spec in GLOBAL_CALLBACK_LIST
        if spec["output"] == "duyuru-listesi.children"
    ]
    assert len(specs) == 1
    assert specs[0]["prevent_initial_call"] is False


def test_load_duyurular_pathname_guard(duyurular_module, monkeypatch):
    assert duyurular_module.load_duyurular("/baska-sayfa") == ""

    monkeypatch.setattr(
        duyurular_module._tefas_api, "duyurular", lambda: []
    )
    empty_state = duyurular_module.load_duyurular(None)
    assert empty_state != ""
    assert "TEFAS duyurusu bulunmamaktadır" in str(empty_state)
