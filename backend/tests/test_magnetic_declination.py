from datetime import date
from unittest.mock import MagicMock, patch

import pytest

from services import magnetic_declination as md

DAY = date(2026, 12, 19)


def _response(declination, status=200):
    resp = MagicMock()
    resp.status_code = status
    resp.json.return_value = {"result": [{"declination": declination}]}
    return resp


@pytest.fixture(autouse=True)
def _reset(monkeypatch):
    md.clear_cache_for_tests()
    monkeypatch.setenv("NOAA_GEOMAG_KEY", "test-key")
    yield
    md.clear_cache_for_tests()


def test_unconfigured_reports_unavailable_without_calling_noaa(monkeypatch):
    monkeypatch.delenv("NOAA_GEOMAG_KEY")
    with patch.object(md, "fetch_with_curl") as fetch:
        result = md.get_declination(52.07, 4.3, DAY)
    assert result == {"available": False, "reason": "not_configured"}
    fetch.assert_not_called()


def test_returns_declination_and_snaps_to_whole_degree():
    with patch.object(md, "fetch_with_curl", return_value=_response(2.9)) as fetch:
        result = md.get_declination(52.07, 4.3, DAY)
    assert result["available"] is True
    assert result["declination_deg"] == 2.9
    url = fetch.call_args.args[0]
    assert "lat1=52.0" in url and "lon1=4.0" in url and "key=test-key" in url


def test_cache_serves_nearby_points_same_day_only():
    with patch.object(md, "fetch_with_curl", return_value=_response(2.9)) as fetch:
        md.get_declination(52.07, 4.3, DAY)
        md.get_declination(51.9, 3.8, DAY)
        assert fetch.call_count == 1
        md.get_declination(52.07, 4.3, date(2026, 12, 20))
        assert fetch.call_count == 2


def test_upstream_error_turns_option_off_and_is_not_cached():
    with patch.object(md, "fetch_with_curl", return_value=_response(0, status=500)):
        assert md.get_declination(10, 10, DAY) == {
            "available": False,
            "reason": "upstream_unavailable",
        }
    with patch.object(md, "fetch_with_curl", return_value=_response(1.5)):
        assert md.get_declination(10, 10, DAY)["declination_deg"] == 1.5


def test_malformed_payload_is_unavailable():
    bad = MagicMock()
    bad.status_code = 200
    bad.json.return_value = {"result": []}
    with patch.object(md, "fetch_with_curl", return_value=bad):
        assert md.get_declination(10, 10, DAY)["available"] is False
