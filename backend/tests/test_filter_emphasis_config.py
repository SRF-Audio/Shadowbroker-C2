import pytest
from fastapi.testclient import TestClient

from services import config as config_module


@pytest.fixture
def client(monkeypatch):
    import main

    config_module.get_settings.cache_clear()
    yield TestClient(main.app, raise_server_exceptions=False)
    config_module.get_settings.cache_clear()


def test_defaults_are_served_without_admin_auth(client):
    r = client.get("/api/filter-emphasis-config")
    assert r.status_code == 200
    assert r.json() == {
        "fit": {
            "enabled": True,
            "margin_px": 64,
            "min_zoom": 2.0,
            "max_zoom": 10.0,
            "duration_ms": 1500,
        },
        "highlight": {
            "enabled": True,
            "color": "#e879f9",
            "width_px": 3.0,
            "radius_px": 14.0,
            "opacity": 0.9,
        },
    }


def test_environment_overrides_reach_the_browser(client, monkeypatch):
    monkeypatch.setenv("FILTER_FIT_MAX_ZOOM", "7")
    monkeypatch.setenv("FILTER_FIT_MARGIN_PX", "120")
    monkeypatch.setenv("FILTER_HIGHLIGHT_ENABLED", "false")
    monkeypatch.setenv("FILTER_HIGHLIGHT_COLOR", "#00ff00")
    config_module.get_settings.cache_clear()
    body = client.get("/api/filter-emphasis-config").json()
    assert body["fit"]["max_zoom"] == 7.0
    assert body["fit"]["margin_px"] == 120
    assert body["highlight"]["enabled"] is False
    assert body["highlight"]["color"] == "#00ff00"


def test_invalid_values_are_clamped_or_replaced(client, monkeypatch):
    monkeypatch.setenv("FILTER_FIT_MIN_ZOOM", "9")
    monkeypatch.setenv("FILTER_FIT_MAX_ZOOM", "4")
    monkeypatch.setenv("FILTER_HIGHLIGHT_COLOR", "red; drop")
    monkeypatch.setenv("FILTER_HIGHLIGHT_OPACITY", "5")
    config_module.get_settings.cache_clear()
    body = client.get("/api/filter-emphasis-config").json()
    assert body["fit"]["min_zoom"] == 9.0
    assert body["fit"]["max_zoom"] == 9.0
    assert body["highlight"]["color"] == "#e879f9"
    assert body["highlight"]["opacity"] == 1.0
