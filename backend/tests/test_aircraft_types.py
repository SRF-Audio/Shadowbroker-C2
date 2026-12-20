import pytest

from services.fetchers import aircraft_database as adb
from services.fetchers import aircraft_types as att

_TABLE = {
    "E35L": ["EMBRAER EMB-135 Legacy", "L2J", "M"],
    "E3CF": ["BOEING E-3 Sentry (CFM56)", "L4J", "H"],
    "H60": ["SIKORSKY UH-60 Black Hawk", "H2T", "M"],
    "BE35": ["BEECH 35 Bonanza", "L1P", "L"],
}


@pytest.fixture(autouse=True)
def loaded(monkeypatch):
    monkeypatch.setattr(att, "_types_by_code", att.parse_types(_TABLE))
    monkeypatch.setattr(att, "_wiki_title_by_code", {})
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


def test_helicopter_comes_from_engine_class():
    assert att.lookup_type("H60")["is_helicopter"] is True
    assert att.lookup_type("E3CF")["is_helicopter"] is False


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


def test_wiki_title_searches_once_without_variant_suffix(monkeypatch):
    queries = []

    def search(query):
        queries.append(query)
        return "Boeing E-3 Sentry"

    monkeypatch.setattr("services.region_dossier.search_wikipedia_title", search)
    assert att.resolve_wiki_title("E3CF") == "Boeing E-3 Sentry"
    assert att.resolve_wiki_title("E3CF") == "Boeing E-3 Sentry"
    assert queries == ["BOEING E-3 Sentry"]


def test_failed_title_search_is_not_cached(monkeypatch):
    results = iter([None, "Embraer ERJ 135"])
    monkeypatch.setattr("services.region_dossier.search_wikipedia_title", lambda _q: next(results))
    assert att.resolve_wiki_title("E35L") is None
    assert att.resolve_wiki_title("E35L") == "Embraer ERJ 135"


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


def test_published_flight_fills_type_from_airframe_table_when_feed_has_none(monkeypatch):
    published = _published(
        monkeypatch,
        {"hex": "bbbbbb", "flight": "MIL1", "lat": 40.0, "lon": -100.0, "alt_baro": 30000, "gs": 300.0},
    )
    flight = published[0]
    assert flight["type_code"] == "E3CF"
    assert flight["is_military"] is True
