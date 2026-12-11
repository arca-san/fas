# -*- coding: utf-8 -*-
"""getFplFonList şema normalizasyonu (fonKodu/fonUnvan ↔ fonKod/unvan)."""

import pytest

from data.fetchers import _tefas_api


@pytest.fixture(autouse=True)
def _reset_cache(monkeypatch):
    """Her testte cache'i sıfırla ve ağa çıkma."""
    monkeypatch.setattr(_tefas_api, "_tum_fonlar_cache", None)

    def _no_network(*args, **kwargs):
        raise AssertionError("tum_fonlar() ağa çıkmamalı: _post stub'lanmalı")

    monkeypatch.setattr(_tefas_api, "_post", _no_network)
    yield
    _tefas_api._tum_fonlar_cache = None


def _stub_post(monkeypatch, payload):
    monkeypatch.setattr(_tefas_api, "_post", lambda path, body, **kwargs: payload)


def _dropdown_options(fonlar):
    return [(f["fonKod"], f"{f['fonKod']} - {f['unvan']}")
            for f in fonlar if f.get("fonKod")]


def test_canonical_schema_is_mirrored(monkeypatch):
    _stub_post(monkeypatch, {"data": [{"fonKodu": "AAA", "fonUnvan": "A Fonu"}]})
    fonlar = _tefas_api.tum_fonlar()
    assert len(fonlar) == 1
    f = fonlar[0]
    assert f["fonKodu"] == f["fonKod"] == "AAA"
    assert f["fonUnvan"] == f["unvan"] == "A Fonu"


def test_legacy_schema_is_mirrored(monkeypatch):
    _stub_post(monkeypatch, {"data": [{"fonKod": "BBB", "unvan": "B Fonu"}]})
    fonlar = _tefas_api.tum_fonlar()
    assert len(fonlar) == 1
    f = fonlar[0]
    assert f["fonKodu"] == f["fonKod"] == "BBB"
    assert f["fonUnvan"] == f["unvan"] == "B Fonu"


def test_empty_payload(monkeypatch):
    _stub_post(monkeypatch, {"data": []})
    assert _tefas_api.tum_fonlar() == []


def test_malformed_rows_never_pass_the_code_filter(monkeypatch):
    _stub_post(monkeypatch, {"data": [{}]})
    fonlar = _tefas_api.tum_fonlar()
    assert all(not f.get("fonKod") for f in fonlar)
    assert _dropdown_options(fonlar) == []


def test_dropdown_options_for_two_rows(monkeypatch):
    _stub_post(monkeypatch, {"data": [
        {"fonKodu": "AAA", "fonUnvan": "A Fonu"},
        {"fonKod": "BBB", "unvan": "B Fonu"},
    ]})
    options = _dropdown_options(_tefas_api.tum_fonlar())
    assert len(options) == 2
    assert all(kod and etiket for kod, etiket in options)
    assert options == [("AAA", "AAA - A Fonu"), ("BBB", "BBB - B Fonu")]


def test_extra_fields_are_preserved(monkeypatch):
    _stub_post(monkeypatch, {"data": [{"fonKodu": "AAA", "fonUnvan": "A Fonu",
                                       "kurucu": "X Portföy"}]})
    f = _tefas_api.tum_fonlar()[0]
    assert f["kurucu"] == "X Portföy"
