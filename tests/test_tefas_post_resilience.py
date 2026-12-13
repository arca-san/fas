# -*- coding: utf-8 -*-
"""_post dayanıklılığı: Accept-Encoding ve bozuk JSON gövdesi."""

import pytest

from data.fetchers import _tefas_api


class _FakeResponse:
    def __init__(self, text, content_type="application/json", status_code=200):
        self.text = text
        self.status_code = status_code
        self.headers = {"content-type": content_type}
        self._text = text

    def raise_for_status(self):
        pass

    def json(self):
        import json
        return json.loads(self._text)


class _FakeSession:
    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = 0

    def post(self, *args, **kwargs):
        self.calls += 1
        return self._responses.pop(0)


@pytest.fixture(autouse=True)
def _isolate(monkeypatch):
    """Ağa çıkma, bekleme yapma, global session state'ini sıfırla."""
    monkeypatch.setattr(_tefas_api.time, "sleep", lambda _s: None)
    monkeypatch.setattr(_tefas_api, "_session", None)
    monkeypatch.setattr(_tefas_api, "_session_init_time", 0.0)
    monkeypatch.setattr(_tefas_api, "_last_request_time", 0.0)


def test_accept_encoding_only_advertises_decodable_formats():
    # Bu ortamda zstd decoder'ı kurulu değil → başlıkta zstd olmamalı.
    encodings = [e.strip() for e in _tefas_api._ACCEPT_ENCODING.split(",")]
    try:
        import zstandard  # noqa: F401
        has_zstd = True
    except ImportError:
        has_zstd = False
    assert ("zstd" in encodings) == has_zstd
    # Her zaman çözülebilen temel yöntemler mevcut olmalı.
    assert "gzip" in encodings and "deflate" in encodings


def test_invalid_json_body_is_retried_not_raised(monkeypatch):
    session = _FakeSession([
        _FakeResponse("<html>TSPD challenge</html>"),   # bozuk JSON
        _FakeResponse('{"data": [1, 2, 3]}'),           # geçerli yanıt
    ])
    monkeypatch.setattr(_tefas_api, "_get_session", lambda: session)

    result = _tefas_api._post("/api/x", {}, max_retry=3)

    assert result == {"data": [1, 2, 3]}
    assert session.calls == 2


def test_invalid_json_body_exhausting_retries_raises_tefas_error(monkeypatch):
    session = _FakeSession([_FakeResponse("not json") for _ in range(3)])
    monkeypatch.setattr(_tefas_api, "_get_session", lambda: session)

    with pytest.raises(_tefas_api.TefasAPIError):
        _tefas_api._post("/api/x", {}, max_retry=3)
    assert session.calls == 3
