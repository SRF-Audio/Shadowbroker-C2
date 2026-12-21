import pytest
import requests

from services import aircraft_photos as photos

_PAYLOAD = {
    "photos": [
        {
            "id": "1",
            "thumbnail": {"src": "https://t.plnspttrs.net/a_t.jpg"},
            "thumbnail_large": {"src": "https://t.plnspttrs.net/a_280.jpg"},
            "link": "https://www.planespotters.net/photo/1/n628ts?utm_source=api",
            "photographer": "Demo Borstell",
        }
    ]
}


class _Response:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))

    def json(self):
        return self._payload


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(photos, "_cache", {})
    monkeypatch.setattr(photos, "_user_agent", lambda: "test (+https://example.org/contact)")


def test_parse_prefers_the_large_thumbnail_and_keeps_credit():
    assert photos.parse_photo(_PAYLOAD) == {
        "image_url": "https://t.plnspttrs.net/a_280.jpg",
        "page_url": "https://www.planespotters.net/photo/1/n628ts?utm_source=api",
        "photographer": "Demo Borstell",
    }


def test_parse_gives_none_without_photos():
    assert photos.parse_photo({"photos": []}) is None
    assert photos.parse_photo({"error": "x"}) is None
    assert photos.parse_photo(None) is None


def test_lookup_rejects_anything_that_is_not_a_hex(monkeypatch):
    calls = []
    monkeypatch.setattr(photos.requests, "get", lambda *a, **k: calls.append(a) or _Response(_PAYLOAD))
    assert photos.lookup_photo("../etc/x") is None
    assert photos.lookup_photo("12345") is None
    assert photos.lookup_photo("") is None
    assert calls == []


def test_lookup_is_cached_and_sends_the_contact_user_agent(monkeypatch):
    seen = []

    def get(url, timeout, headers):
        seen.append((url, headers["User-Agent"]))
        return _Response(_PAYLOAD)

    monkeypatch.setattr(photos.requests, "get", get)
    assert photos.lookup_photo("A835AF")["photographer"] == "Demo Borstell"
    assert photos.lookup_photo("a835af")["photographer"] == "Demo Borstell"
    assert seen == [("https://api.planespotters.net/pub/photos/hex/a835af", "test (+https://example.org/contact)")]


def test_a_miss_is_cached_so_the_api_is_not_asked_again(monkeypatch):
    calls = []
    monkeypatch.setattr(photos.requests, "get", lambda *a, **k: calls.append(1) or _Response({"photos": []}))
    assert photos.lookup_photo("4840d6") is None
    assert photos.lookup_photo("4840d6") is None
    assert len(calls) == 1


def test_a_failed_request_is_not_cached(monkeypatch):
    results = iter([_Response({}, 503), _Response(_PAYLOAD)])
    monkeypatch.setattr(photos.requests, "get", lambda *a, **k: next(results))
    assert photos.lookup_photo("a835af") is None
    assert photos.lookup_photo("a835af") is not None


def test_user_agent_carries_a_contact(monkeypatch):
    monkeypatch.undo()
    monkeypatch.setenv("PLANESPOTTERS_CONTACT", "ops@example.org")
    assert photos._user_agent().endswith("(+ops@example.org)")
    monkeypatch.delenv("PLANESPOTTERS_CONTACT")
    assert photos._user_agent().endswith(f"(+{photos.DEFAULT_CONTACT})")


def test_photo_route(client, monkeypatch):
    monkeypatch.setattr(photos.requests, "get", lambda *a, **k: _Response(_PAYLOAD))
    ok = client.get("/api/aircraft-photos/a835af")
    assert ok.status_code == 200
    assert ok.json()["photographer"] == "Demo Borstell"
    assert client.get("/api/aircraft-photos/zzzzzz").status_code == 404
