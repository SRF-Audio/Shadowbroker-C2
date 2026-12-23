import time

import pytest

from services import ais_stream
from services.fetchers import _store, aishub_fallback


@pytest.fixture
def clean_vessels():
    with ais_stream._vessels_lock:
        ais_stream._vessels.clear()
    yield
    with ais_stream._vessels_lock:
        ais_stream._vessels.clear()


class _Response:
    status_code = 200

    def __init__(self, text):
        self.text = text


def _aishub_payload(mmsi):
    import json

    return json.dumps(
        [
            {"ERROR": False, "USERNAME": "u", "FORMAT": "1", "RECORDS": 1},
            [
                {
                    "MMSI": mmsi,
                    "LATITUDE": 40.0,
                    "LONGITUDE": -73.0,
                    "SOG": 5.0,
                    "COG": 90,
                    "HEADING": 90,
                    "NAME": "SHIP",
                    "TYPE": 70,
                }
            ],
        ]
    )


def _poll_aishub(monkeypatch, mmsi):
    monkeypatch.setenv("AISHUB_USERNAME", "u")
    monkeypatch.setattr(aishub_fallback, "_should_run_fallback", lambda: True)
    monkeypatch.setattr(
        aishub_fallback, "fetch_with_curl", lambda *a, **kw: _Response(_aishub_payload(mmsi))
    )
    assert aishub_fallback.fetch_aishub_vessels() == 1


def _age(mmsi, seconds):
    with ais_stream._vessels_lock:
        ais_stream._vessels[mmsi]["_updated"] -= seconds


def test_aishub_vessel_survives_until_second_poll_is_missed(monkeypatch, clean_vessels):
    monkeypatch.setenv("AISHUB_POLL_INTERVAL_MINUTES", "20")
    _poll_aishub(monkeypatch, 111111111)

    _age(111111111, 20 * 60)
    ais_stream.prune_stale_vessels()
    assert len(ais_stream.get_ais_vessels()) == 1

    _age(111111111, 21 * 60)
    ais_stream.prune_stale_vessels()
    assert ais_stream.get_ais_vessels() == []


def test_live_vessel_still_expires_after_fifteen_minutes(clean_vessels):
    with ais_stream._vessels_lock:
        ais_stream._vessels[222222222] = {
            "mmsi": 222222222,
            "lat": 1.0,
            "lng": 2.0,
            "_updated": time.time() - 901,
        }
    ais_stream.prune_stale_vessels()
    assert ais_stream.get_ais_vessels() == []


def test_live_report_resets_the_polled_source_window(monkeypatch, clean_vessels):
    monkeypatch.setenv("AISHUB_POLL_INTERVAL_MINUTES", "20")
    _poll_aishub(monkeypatch, 333333333)

    ais_stream.ingest_ais_catcher(
        [{"mmsi": 333333333, "type": 1, "lat": 41.0, "lon": -72.0, "speed": 3, "course": 10}]
    )
    _age(333333333, 901)
    ais_stream.prune_stale_vessels()
    assert ais_stream.get_ais_vessels() == []


def test_every_carrier_has_a_unique_delta_id(tmp_path, monkeypatch):
    from services import carrier_tracker

    now = "2026-12-18T00:00:00Z"
    with carrier_tracker._positions_lock:
        carrier_tracker._carrier_positions.clear()
        for hull in list(carrier_tracker.CARRIER_REGISTRY)[:3]:
            carrier_tracker._carrier_positions[hull] = {
                "lat": 10.0,
                "lng": 20.0 + len(hull),
                "heading": 0,
                "desc": "",
                "source": "test",
                "source_url": "",
                "position_source_at": now,
            }
    try:
        carriers = carrier_tracker.get_carrier_positions()
    finally:
        with carrier_tracker._positions_lock:
            carrier_tracker._carrier_positions.clear()

    ids = [_store.entity_id_for_layer("ships", c) for c in carriers]
    assert len(ids) == 3
    assert all(ids)
    assert len(set(ids)) == 3
