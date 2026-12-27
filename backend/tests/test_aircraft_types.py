import pytest

from services.fetchers import aircraft_database as adb
from services.fetchers import aircraft_types as att

_TABLE = {
    "E35L": ["EMBRAER EMB-135 Legacy", "L2J", "M"],
    "E3CF": ["BOEING E-3 Sentry (CFM56)", "L4J", "H"],
    "H60": ["SIKORSKY UH-60 Black Hawk", "H2T", "M"],
    "BE35": ["BEECH 35 Bonanza", "L1P", "L"],
    "AT72": ["ATR 72", "L2T", "M"],
    "MD90": ["MCDONNELL-DOUGLAS MD-90", "L2J", "M"],
    "C172": ["CESSNA 172 Skyhawk", "L1P", "L"],
    "V22": ["BELL-BOEING V-22 Osprey", "R2T", "M"],
    "GLID": ["SCHLEICHER ASK-21", "L0-", "-"],
}


@pytest.fixture(autouse=True)
def loaded(monkeypatch):
    monkeypatch.setattr(att, "_types_by_code", att.parse_types(_TABLE))
    monkeypatch.setattr(
        adb,
        "_aircraft_by_hex",
        {
            "aaaaaa": ("E35L", "EMBRAER EMB-135 Legacy", "N135XX", False),
            "bbbbbb": ("E3CF", "BOEING E-3 Sentry", "", True),
            "cccccc": ("", "", "", False),
        },
    )


def test_exact_code_resolves_to_its_own_type():
    assert att.lookup_type("E35L")["type_name"] == "EMBRAER EMB-135 Legacy"
    assert att.lookup_type("e35l")["type_code"] == "E35L"


def test_similar_codes_never_match_by_pattern():
    assert att.lookup_type("E3") is None
    assert att.lookup_type("E35") is None
    assert att.lookup_type("BE3") is None
    assert att.lookup_type("") is None


@pytest.mark.parametrize(
    "code,expected",
    [
        ("H60", "helicopter"),
        ("V22", "tiltrotor"),
        ("AT72", "turboprop"),
        ("E3CF", "jet"),
        ("MD90", "jet"),
        ("C172", "piston"),
        ("GLID", "other"),
    ],
)
def test_aircraft_class_comes_from_the_icao_description(code, expected):
    assert att.lookup_type(code)["aircraft_class"] == expected


def test_md90_is_a_jet_and_not_a_helicopter():
    assert att.is_helicopter_type("MD90") is False
    assert att.is_helicopter_type("H60") is True
    assert att.is_helicopter_type("V22") is False
    assert att.is_helicopter_type("NOPE") is False


def test_rotorcraft_emitter_category_makes_any_type_a_helicopter():
    assert att.describe_aircraft("zzzzzz", "ZZZZ", None, "", "A7")["aircraft_class"] == "helicopter"
    assert att.describe_aircraft("zzzzzz", "AT72", None, "", "A3")["aircraft_class"] == "turboprop"


def test_civil_e35l_is_not_military_and_not_an_e3():
    identity = att.describe_aircraft("aaaaaa", "E35L")
    assert identity["type_name"] == "EMBRAER EMB-135 Legacy"
    assert identity["is_military"] is False
    assert identity["photo_key"] == "N135XX"


def test_military_flag_comes_from_airframe_table():
    identity = att.describe_aircraft("bbbbbb", "")
    assert identity["type_code"] == "E3CF"
    assert identity["is_military"] is True
    assert identity["photo_key"] == "bbbbbb"


def test_feed_values_win_over_the_airframe_table():
    identity = att.describe_aircraft("bbbbbb", "BE35", 0, "n1a")
    assert identity["type_code"] == "BE35"
    assert identity["type_name"] == "BEECH 35 Bonanza"
    assert identity["is_military"] is False
    assert identity["photo_key"] == "N1A"
    assert att.describe_aircraft("aaaaaa", "E35L", 1)["is_military"] is True


def test_missing_hex_gives_unknown_fields():
    identity = att.describe_aircraft("zzzzzz", "")
    assert identity == {
        "type_code": "",
        "type_name": "",
        "type_article_url": "",
        "aircraft_class": "",
        "is_military": False,
        "photo_key": "zzzzzz",
    }


def test_unlisted_type_code_falls_back_to_airframe_long_name():
    identity = att.describe_aircraft("bbbbbb", "")
    assert identity["type_name"] == "BOEING E-3 Sentry (CFM56)"
    adb._aircraft_by_hex["dddddd"] = ("ZZZZ", "Odd Machine", "", False)
    assert att.describe_aircraft("dddddd", "")["type_name"] == "Odd Machine"


def test_failed_refresh_keeps_last_good_table(monkeypatch):
    def boom(*_args, **_kwargs):
        raise OSError("offline")

    monkeypatch.setattr(att.requests, "get", boom)
    assert att.refresh_aircraft_types(force=True) is True
    assert att.lookup_type("E35L") is not None


def test_empty_table_is_rejected():
    with pytest.raises(ValueError):
        att.parse_types({})


def _published(monkeypatch, record):
    from services.fetchers import flights as flights_module
    from services.fetchers._store import _data_lock, latest_data

    monkeypatch.setattr(flights_module, "lookup_route", lambda _: None)
    with _data_lock:
        latest_data["flights"] = []
        latest_data["commercial_flights"] = []
        latest_data["private_flights"] = []
        latest_data["private_jets"] = []
    flights_module._classify_and_publish([record])
    with _data_lock:
        return list(latest_data.get("flights", []))


def test_published_flight_carries_backend_resolved_identity(monkeypatch):
    published = _published(
        monkeypatch,
        {"hex": "aaaaaa", "flight": "ZSX1", "r": "N135XX", "t": "E35L", "lat": 40.0, "lon": -100.0, "alt_baro": 30000, "gs": 300.0},
    )
    flight = published[0]
    assert flight["type_code"] == "E35L"
    assert flight["type_name"] == "EMBRAER EMB-135 Legacy"
    assert flight["is_military"] is False
    assert flight["photo_key"] == "N135XX"
    assert flight["aircraft_class"] == "jet"
    assert flight["aircraft_category"] == "plane"


def test_published_flight_fills_type_from_airframe_table_when_feed_has_none(monkeypatch):
    published = _published(
        monkeypatch,
        {"hex": "bbbbbb", "flight": "MIL1", "lat": 40.0, "lon": -100.0, "alt_baro": 30000, "gs": 300.0},
    )
    flight = published[0]
    assert flight["type_code"] == "E3CF"
    assert flight["is_military"] is True


def test_published_helicopter_and_md90_categories_follow_the_type_table(monkeypatch):
    heli = _published(
        monkeypatch,
        {"hex": "aaaaaa", "flight": "H1", "t": "H60", "lat": 40.0, "lon": -100.0, "alt_baro": 3000, "gs": 100.0},
    )[0]
    assert heli["aircraft_class"] == "helicopter"
    assert heli["aircraft_category"] == "heli"
    airliner = _published(
        monkeypatch,
        {"hex": "aaaaab", "flight": "M1", "t": "MD90", "lat": 40.0, "lon": -100.0, "alt_baro": 30000, "gs": 400.0},
    )[0]
    assert airliner["aircraft_category"] == "plane"
