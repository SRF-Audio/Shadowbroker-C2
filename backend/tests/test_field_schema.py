import pytest

from services import ais_stream
from services.fetchers import _store, flights
from services.fetchers.plane_alert import _PLANE_ALERT_DB
from services.field_schema import FIELD_SCHEMA, field_schema, has_path

TYPE_CHECKS = {
    "string": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
}

AIRCRAFT_LAYERS = (
    "commercial_flights",
    "private_jets",
    "private_flights",
    "tracked_flights",
    "military_flights",
)


def _value_at(record, path):
    node = record
    for part in path.split("."):
        node = node[part]
    return node


def _live_aircraft_records():
    icao = next(iter(_PLANE_ALERT_DB))
    raw = {
        "hex": icao,
        "flight": "UAL123",
        "lat": 52.1,
        "lon": 4.4,
        "alt_baro": 35000,
        "gs": 450.0,
        "track": 270,
        "t": "B738",
        "r": "N12345",
        "squawk": "1200",
        "source": "adsb.lol",
    }
    flights._classify_and_publish([raw])
    records = []
    with _store._data_lock:
        for layer in AIRCRAFT_LAYERS:
            records.extend(_store.latest_data.get(layer) or [])
    return records


@pytest.fixture()
def clean_store():
    keys = (*AIRCRAFT_LAYERS, "flights", "gps_jamming")
    with _store._data_lock:
        backup = {k: _store.latest_data.get(k) for k in keys}
        for k in AIRCRAFT_LAYERS:
            _store.latest_data[k] = []
    yield
    with _store._data_lock:
        _store.latest_data.update(backup)


@pytest.fixture()
def one_vessel():
    with ais_stream._vessels_lock:
        backup = dict(ais_stream._vessels)
        ais_stream._vessels.clear()
        ais_stream._vessels[227006760] = {
            "lat": 51.9,
            "lng": 4.1,
            "name": "TESTSHIP",
            "type": "cargo",
            "ais_type_code": 70,
            "sog": 12.3,
            "cog": 88.0,
            "heading": 90,
            "callsign": "PH123",
            "destination": "ROTTERDAM",
            "imo": 9321483,
            "_updated": ais_stream.time.time(),
        }
    yield
    with ais_stream._vessels_lock:
        ais_stream._vessels.clear()
        ais_stream._vessels.update(backup)


def test_every_declared_aircraft_field_is_in_the_live_record(clean_store):
    records = _live_aircraft_records()
    assert records
    for spec in FIELD_SCHEMA["aircraft"]:
        holders = [r for r in records if has_path(r, spec.record_path)]
        assert holders, f"aircraft field {spec.name} missing from live records"
        for record in holders:
            value = _value_at(record, spec.record_path)
            assert TYPE_CHECKS[spec.type](value), f"{spec.name} is not {spec.type}"


def test_every_declared_vessel_field_is_in_the_live_record(one_vessel):
    records = ais_stream.get_ais_vessels()
    assert len(records) == 1
    for spec in FIELD_SCHEMA["vessels"]:
        assert has_path(records[0], spec.record_path), f"vessel field {spec.name} missing"
        assert TYPE_CHECKS[spec.type](_value_at(records[0], spec.record_path))


def test_vessel_record_exports_ais_type_code(one_vessel):
    assert ais_stream.get_ais_vessels()[0]["ais_type_code"] == 70


def test_field_names_are_unique_within_a_layer():
    for specs in FIELD_SCHEMA.values():
        names = [s.name for s in specs]
        assert len(names) == len(set(names))


def test_endpoint_serves_the_registry(client):
    response = client.get("/api/field-schema")
    assert response.status_code == 200
    assert response.json() == field_schema()
