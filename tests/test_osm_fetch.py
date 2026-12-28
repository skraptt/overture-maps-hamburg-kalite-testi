import pytest
import requests

from ovq import osm


class FakeResp:
    def __init__(self, status, payload=None, text=""):
        self.status_code, self._payload, self.text = status, payload, text

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(osm.time, "sleep", lambda s: None)


def test_retries_then_succeeds(monkeypatch):
    calls = []
    answers = iter([FakeResp(502), FakeResp(200, {"elements": []})])
    monkeypatch.setattr(osm.requests, "post", lambda url, **kw: calls.append(url) or next(answers))
    assert osm.fetch_raw((0, 0, 1, 1)) == {"elements": []}
    assert calls == [osm.DEFAULT_OVERPASS_URL] * 2


def test_falls_back_to_mirror(monkeypatch):
    calls = []

    def post(url, **kw):
        calls.append(url)
        if url == osm.DEFAULT_OVERPASS_URL:
            return FakeResp(502)
        return FakeResp(200, text="<p>Error</p>")  if url == osm.FALLBACK_OVERPASS_URLS[0] \
            else FakeResp(200, {"elements": [1]})

    monkeypatch.setattr(osm.requests, "post", post)
    assert osm.fetch_raw((0, 0, 1, 1)) == {"elements": [1]}
    assert calls[-1] == osm.FALLBACK_OVERPASS_URLS[1]


def test_all_fail(monkeypatch):
    monkeypatch.setattr(osm.requests, "post", lambda url, **kw: FakeResp(503))
    with pytest.raises(RuntimeError, match="All Overpass servers failed"):
        osm.fetch_raw((0, 0, 1, 1))
