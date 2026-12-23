import pytest

from services.fetchers import plane_alert


@pytest.mark.parametrize(
    "icao,fleet",
    [("adfdf8", "AF1"), ("ADFEB7", "AF2"), ("ae5e76", "M1")],
)
def test_potus_fleet_aircraft_carry_fleet_and_operator(icao, fleet):
    flight = plane_alert.enrich_with_plane_alert({"icao24": icao})
    assert flight["potus_fleet"] == fleet
    assert flight["alert_operator"]


def test_non_potus_aircraft_has_no_fleet():
    flight = plane_alert.enrich_with_plane_alert({"icao24": "000000"})
    assert "potus_fleet" not in flight
