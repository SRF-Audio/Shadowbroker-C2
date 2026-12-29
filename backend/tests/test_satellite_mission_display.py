from services.fetchers import satellites as sat_mod
from services.fetchers.satellites import _apply_mission_display


def test_known_mission_gets_label_and_color():
    sat = _apply_mission_display([{"mission": "navigation"}])[0]
    assert sat["mission_label"] == "🔵 NAVIGATION"
    assert sat["color"] == "#4488ff"


def test_unlisted_mission_falls_back_to_spaced_upper_case_and_grey():
    sat = _apply_mission_display([{"mission": "deep_space_relay"}])[0]
    assert sat["mission_label"] == "⚪ DEEP SPACE RELAY"
    assert sat["color"] == "#aaaaaa"


def test_every_producible_mission_has_a_readable_label():
    missions = {"general"}
    missions.update(v["mission"] for v in sat_mod._CELESTRAK_VISIBLE_GROUPS.values())
    missions.update(v["mission"] for v in sat_mod._TLE_VISIBLE_FALLBACK_TERMS.values())
    missions.update(meta["mission"] for _, meta in sat_mod._SAT_INTEL_DB)
    sats = _apply_mission_display([{"mission": m} for m in sorted(missions)])
    for sat in sats:
        assert sat["mission"] in sat_mod._MISSION_LABELS
        assert "_" not in sat["mission_label"]
        assert not sat["mission_label"].startswith("⚪") or sat["mission"] == "general"


def test_earth_observation_label_has_no_underscore():
    sat = _apply_mission_display([{"mission": "earth_observation"}])[0]
    assert sat["mission_label"] == "🌍 EARTH OBSERVATION"


def test_missing_mission_is_general():
    sat = _apply_mission_display([{}])[0]
    assert sat["mission_label"] == "⚪ GENERAL"
    assert sat["color"] == "#aaaaaa"
