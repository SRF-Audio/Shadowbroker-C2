from __future__ import annotations

from datetime import datetime, timezone

import pytest


class TestStampPositionTimes:
    def test_position_time_is_response_time_minus_seen_pos(self):
        from services.fetchers.flights import _stamp_position_times

        aircraft = _stamp_position_times(
            {"now": 1_797_289_000_000, "ac": [{"hex": "a1", "seen_pos": 12.5}]}
        )
        assert aircraft[0]["pos_ts"] == pytest.approx(1_797_288_987.5)

    def test_missing_seen_pos_leaves_position_time_unset(self):
        from services.fetchers.flights import _stamp_position_times

        aircraft = _stamp_position_times({"now": 1_797_289_000_000, "ac": [{"hex": "a1"}]})
        assert "pos_ts" not in aircraft[0]

    def test_missing_response_time_leaves_position_time_unset(self):
        from services.fetchers.flights import _stamp_position_times

        aircraft = _stamp_position_times({"ac": [{"hex": "a1", "seen_pos": 3}]})
        assert "pos_ts" not in aircraft[0]

    def test_empty_response(self):
        from services.fetchers.flights import _stamp_position_times

        assert _stamp_position_times({}) == []


class TestAishubPositionTime:
    def test_time_field_is_parsed_as_utc(self):
        from services.fetchers.aishub_fallback import _normalize_record

        record = _normalize_record(
            {
                "MMSI": 244123456,
                "LATITUDE": 52.0,
                "LONGITUDE": 4.0,
                "TIME": "2026-12-23 06:00:00 GMT",
            }
        )
        expected = datetime(2026, 12, 23, 6, 0, 0, tzinfo=timezone.utc).timestamp()
        assert record["pos_ts"] == expected

    def test_missing_time_is_none(self):
        from services.fetchers.aishub_fallback import _normalize_record

        record = _normalize_record({"MMSI": 244123456, "LATITUDE": 52.0, "LONGITUDE": 4.0})
        assert record["pos_ts"] is None


class TestShipPositionTime:
    def test_catcher_position_report_stamps_position_time(self):
        from services import ais_stream

        with ais_stream._vessels_lock:
            ais_stream._vessels.pop(244999001, None)
        ais_stream.ingest_ais_catcher(
            [{"mmsi": 244999001, "type": 1, "lat": 52.0, "lon": 4.0, "speed": 10, "course": 90}]
        )
        ships = [s for s in ais_stream.get_ais_vessels() if s["mmsi"] == 244999001]
        with ais_stream._vessels_lock:
            ais_stream._vessels.pop(244999001, None)
        assert len(ships) == 1
        assert ships[0]["pos_ts"] > 0

    def test_static_report_does_not_move_position_time(self):
        from services import ais_stream

        with ais_stream._vessels_lock:
            ais_stream._vessels[244999002] = {
                "mmsi": 244999002,
                "lat": 52.0,
                "lng": 4.0,
                "sog": 5,
                "cog": 90,
                "heading": 90,
                "_updated": 1.0,
                "pos_ts": 1.0,
            }
        ais_stream.ingest_ais_catcher([{"mmsi": 244999002, "type": 5, "shipname": "TEST"}])
        with ais_stream._vessels_lock:
            stamped = ais_stream._vessels[244999002]["pos_ts"]
            ais_stream._vessels.pop(244999002, None)
        assert stamped == 1.0
