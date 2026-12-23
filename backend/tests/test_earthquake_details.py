from services.fetchers.earth_observation import parse_earthquake


def _feature(**props):
    base = {"mag": 4.6, "place": "10 km N of Somewhere", "time": 1766448000000, "url": "https://earthquake.usgs.gov/earthquakes/eventpage/us1"}
    base.update(props)
    return {"id": "us1", "properties": base, "geometry": {"coordinates": [139.5, 35.25, 12.3]}}


def test_parse_includes_depth_time_and_url():
    quake = parse_earthquake(_feature())
    assert quake["depth_km"] == 12.3
    assert quake["time"] == "2025-12-23T00:00:00Z"
    assert quake["url"] == "https://earthquake.usgs.gov/earthquakes/eventpage/us1"


def test_parse_keeps_existing_fields():
    quake = parse_earthquake(_feature())
    assert (quake["id"], quake["mag"], quake["lat"], quake["lng"]) == ("us1", 4.6, 35.25, 139.5)
    assert quake["place"] == "10 km N of Somewhere"


def test_parse_tolerates_missing_time_and_url():
    quake = parse_earthquake(_feature(time=None, url=None))
    assert quake["time"] is None
    assert quake["url"] is None
