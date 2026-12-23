from services.fetchers.satellites import _apply_mission_display


def test_known_mission_gets_label_and_color():
    sat = _apply_mission_display([{"mission": "navigation"}])[0]
    assert sat["mission_label"] == "🔵 NAVIGATION"
    assert sat["color"] == "#4488ff"


def test_unknown_mission_falls_back_to_upper_cased_code_and_grey():
    sat = _apply_mission_display([{"mission": "weather"}])[0]
    assert sat["mission_label"] == "⚪ WEATHER"
    assert sat["color"] == "#aaaaaa"


def test_missing_mission_is_general():
    sat = _apply_mission_display([{}])[0]
    assert sat["mission_label"] == "⚪ GENERAL"
    assert sat["color"] == "#aaaaaa"
