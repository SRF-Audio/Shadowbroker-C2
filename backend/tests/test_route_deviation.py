from services.fetchers import route_database as rdb
from services.fetchers import route_deviation as dev

LHR = (51.4706, -0.4619)
JFK = (40.6398, -73.7789)
ORD = (41.9786, -87.9048)


def test_aircraft_on_great_circle_is_on_route():
    assert dev.classify_route([LHR, JFK], 54.0, -30.0) == dev.ON_ROUTE


def test_aircraft_far_from_leg_is_off_route():
    assert dev.classify_route([LHR, JFK], 30.0, -30.0) == dev.OFF_ROUTE


def test_aircraft_at_origin_is_on_route():
    assert dev.classify_route([LHR, JFK], LHR[0], LHR[1]) == dev.ON_ROUTE


def test_aircraft_past_the_end_beyond_tolerance_is_off_route():
    assert dev.classify_route([LHR, JFK], 40.6, -100.0) == dev.OFF_ROUTE


def test_every_leg_counts_not_only_first_to_last():
    assert dev.classify_route([LHR, JFK, ORD], 41.3, -80.0) == dev.ON_ROUTE
    assert dev.classify_route([LHR, ORD], 41.3, -60.0) == dev.OFF_ROUTE


def test_fewer_than_two_points_is_unknown():
    assert dev.classify_route([LHR], 51.0, 0.0) == dev.UNKNOWN
    assert dev.classify_route([], 51.0, 0.0) == dev.UNKNOWN


def test_degenerate_leg_uses_distance_to_the_point():
    assert dev.classify_route([LHR, LHR], 51.5, -0.5) == dev.ON_ROUTE
    assert dev.classify_route([LHR, LHR], 40.0, -70.0) == dev.OFF_ROUTE


def test_distance_to_leg_matches_known_cross_track():
    assert abs(dev.distance_to_leg_nm((0.0, 0.0), (0.0, 90.0), 1.0, 45.0) - 60.0) < 0.5


def _install(monkeypatch, routes):
    monkeypatch.setattr(rdb, "_routes_by_callsign", routes)
    monkeypatch.setattr(
        rdb,
        "_airports_by_icao",
        {
            "EGLL": {"lat": LHR[0], "lon": LHR[1]},
            "KJFK": {"lat": JFK[0], "lon": JFK[1]},
        },
    )


def test_route_status_unknown_without_route(monkeypatch):
    _install(monkeypatch, {})
    assert rdb.route_status("BAW117", 54.0, -30.0) == dev.UNKNOWN
    assert rdb.route_status("", 54.0, -30.0) == dev.UNKNOWN


def test_route_status_unknown_when_an_airport_is_missing(monkeypatch):
    _install(monkeypatch, {"BAW117": {"airport_icaos": ["EGLL", "KXXX"]}})
    assert rdb.route_status("BAW117", 54.0, -30.0) == dev.UNKNOWN


def test_route_status_unknown_without_position(monkeypatch):
    _install(monkeypatch, {"BAW117": {"airport_icaos": ["EGLL", "KJFK"]}})
    assert rdb.route_status("BAW117", None, -30.0) == dev.UNKNOWN


def test_route_status_on_and_off(monkeypatch):
    _install(monkeypatch, {"BAW117": {"airport_icaos": ["EGLL", "KJFK"]}})
    assert rdb.route_status("baw117", 54.0, -30.0) == dev.ON_ROUTE
    assert rdb.route_status("BAW117", 30.0, -30.0) == dev.OFF_ROUTE
