import sys
import tracemalloc

from services.fetchers.flight_trail_store import FlightTrailStore


def test_append_and_read_round_trip():
    store = FlightTrailStore(max_points=5)
    store.append("abc", 10.5, 20.25, 3000.5, 100)
    store.append("abc", 11.5, 21.25, 3100.5, 160)
    assert store.points("abc") == [[10.5, 20.25, 3000.5, 100.0], [11.5, 21.25, 3100.5, 160.0]]
    assert store.last_position("abc") == (11.5, 21.25)
    assert store.last_point_ts("abc") == 160.0
    assert store.point_count("abc") == 2


def test_points_are_capped_to_the_newest():
    store = FlightTrailStore(max_points=3)
    for i in range(10):
        store.append("abc", float(i), 0.0, 0.0, float(i))
    assert [p[0] for p in store.points("abc")] == [7.0, 8.0, 9.0]
    assert [p[0] for p in store.points("abc", limit=2)] == [8.0, 9.0]


def test_unknown_aircraft_is_empty():
    store = FlightTrailStore(max_points=3)
    assert store.points("nope") == []
    assert store.last_position("nope") is None
    assert store.last_point_ts("nope") == 0
    assert store.point_count("nope") == 0


def test_prune_uses_per_key_ttl():
    store = FlightTrailStore(max_points=3)
    store.touch("old", 0)
    store.touch("kept", 0)
    store.touch("fresh", 950)
    stale = store.prune(1000, lambda k: 14400 if k == "kept" else 300)
    assert stale == ["old"]
    assert len(store) == 2


def test_full_trails_stay_compact():
    tracemalloc.start()
    store = FlightTrailStore(max_points=200)
    for n in range(2000):
        key = f"{n:06x}"
        for i in range(200):
            store.append(key, 40.0 + i * 1e-4, -70.0 + i * 1e-4, 35000.0, 1_700_000_000 + i * 60)
    used = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    per_point = used / (2000 * 200)
    assert per_point < 48


def test_pipeline_keeps_trails_in_store_not_in_payload(monkeypatch):
    import datetime as real_datetime

    from services.fetchers import flights
    from services.fetchers._store import _data_lock, latest_data

    clock = [1_700_000_000.0]

    class FakeNow:
        def timestamp(self):
            return clock[0]

        def isoformat(self):
            return real_datetime.datetime.utcfromtimestamp(clock[0]).isoformat()

    class FakeDatetime:
        @staticmethod
        def utcnow():
            return FakeNow()

    monkeypatch.setattr(flights, "datetime", FakeDatetime)
    monkeypatch.setattr(flights, "lookup_route", lambda callsign: None)
    flights.flight_trails.__init__(flights.FLIGHT_TRAIL_POINTS_PER_FLIGHT)

    for cycle in range(5):
        clock[0] += 65
        raw = [
            {"hex": f"{0x100000 + i:06x}", "flight": f"AB{i:04d}", "lat": 40.0 + i * 0.01 + cycle * 0.01,
             "lon": -70.0 + cycle * 0.01, "track": 90, "alt_baro": 35000, "gs": 400.0, "t": "B738",
             "source": "adsb.lol"}
            for i in range(50)
        ]
        flights._classify_and_publish(raw)

    assert flights.flight_trails.point_count("100000") == 5
    with _data_lock:
        published = list(latest_data["commercial_flights"]) + list(latest_data["private_flights"])
    assert published
    assert all("trail" not in f for f in published)
