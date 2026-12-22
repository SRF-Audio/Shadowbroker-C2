from services.fetchers.marker_details import (
    fire_intensity,
    ioda_outage_details,
    ripe_outage_details,
    ripe_severity,
)


def test_fire_intensity_bands():
    assert fire_intensity(150) == "EXTREME"
    assert fire_intensity(20) == "HIGH"
    assert fire_intensity(5) == "MODERATE"
    assert fire_intensity(1) == "LOW"
    assert fire_intensity(0) == "UNKNOWN"
    assert fire_intensity(None) == "UNKNOWN"


def test_ripe_severity_is_capped():
    assert ripe_severity(1) == 12
    assert ripe_severity(22) == 54
    assert ripe_severity(500) == 80


def test_ripe_details_state_the_derivation():
    details = ripe_outage_details(22, 54)
    assert details["source_label"] == "RIPE Atlas"
    assert details["measure_value"] == "22"
    assert "derived, not measured" in details["severity_note"]
    assert "capped at 80" in details["severity_note"]


def test_ioda_details_report_a_measured_drop():
    details = ioda_outage_details("bgp", 70)
    assert details["source_label"] == "IODA (bgp)"
    assert details["measure_value"] == "70%"
    assert "Measured drop" in details["severity_note"]
