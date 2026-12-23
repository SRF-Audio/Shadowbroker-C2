from services import correlation_engine
from services.correlation_engine import compute_correlations


def test_alerts_carry_type_and_category_labels(monkeypatch):
    zone = {"lat": 1.0, "lng": 2.0, "type": "analysis_zone", "category": "warning"}
    monkeypatch.setattr(
        "services.analysis_zone_store.get_live_zones", lambda: [dict(zone)]
    )
    monkeypatch.setattr(correlation_engine, "_detect_rf_anomalies", lambda data: [])
    monkeypatch.setattr(correlation_engine, "_detect_military_buildups", lambda data: [])
    monkeypatch.setattr(correlation_engine, "_detect_infra_cascades", lambda data: [])

    alerts = compute_correlations({})

    assert alerts[0]["type_label"] == "AGENT ANALYSIS"
    assert alerts[0]["category_label"] == "WARNING"


def test_unknown_type_falls_back_to_uppercase_name():
    labelled = correlation_engine._with_labels({"type": "new_kind"})
    assert labelled["type_label"] == "NEW_KIND"
    assert "category_label" not in labelled
