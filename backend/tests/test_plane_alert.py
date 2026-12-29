from types import SimpleNamespace

import pytest

from services.fetchers import plane_alert

CSV_HEAD = "$ICAO,$Registration,$Operator,$Type,$ICAO Type,#CMPG,$Tag 1,$#Tag 2,$#Tag 3,Category,$#Link\n"


def _csv(*rows):
    return CSV_HEAD + "".join(rows)


@pytest.fixture
def isolated_db(monkeypatch):
    monkeypatch.setattr(plane_alert, "_PLANE_ALERT_DB", {})
    return plane_alert


def test_parse_splits_tags_into_a_list():
    db = plane_alert._parse_plane_alert_csv(
        _csv("a1b2c3,N702CA,Hired Gun Ops,Boeing 747-412BCF,B744,Mil,Cargo,Government Contractor,Airlift,Hired Gun,https://w.wiki/x\n")
    )
    assert db["A1B2C3"]["tags"] == ["Cargo", "Government Contractor", "Airlift"]
    assert db["A1B2C3"]["cmpg"] == "Mil"
    assert db["A1B2C3"]["color"] == "yellow"


def test_parse_drops_empty_tag_columns():
    db = plane_alert._parse_plane_alert_csv(_csv("000004,FAC1282,Air Force,CASA,C295,Mil,Cargo,,,Other Air Forces,\n"))
    assert db["000004"]["tags"] == ["Cargo"]


def test_enrich_sends_tags_as_list_and_military_flag(isolated_db):
    isolated_db._install_plane_alert_db(
        isolated_db._parse_plane_alert_csv(
            _csv(
                "000004,FAC1282,Air Force,CASA,C295,Mil,Cargo,Tactical Transport,,Other Air Forces,\n",
                "000005,N1,Police,Heli,EC35,Pol,Chopper,,,Police Forces,\n",
            )
        )
    )
    mil = isolated_db.enrich_with_plane_alert({"icao24": "000004"})
    pol = isolated_db.enrich_with_plane_alert({"icao24": "000005"})
    assert mil["alert_tags"] == ["Cargo", "Tactical Transport"]
    assert mil["alert_military"] is True
    assert pol["alert_military"] is False


def test_bundled_snapshot_loads_tags_as_lists():
    plane_alert._load_bundled_plane_alert_db()
    assert len(plane_alert._PLANE_ALERT_DB) > 10000
    assert all(isinstance(i["tags"], list) for i in plane_alert._PLANE_ALERT_DB.values())


def _live_rows(n):
    return _csv(*(f"{i:06X},R{i},Op,Type,T,Civ,Tag,,,Distinctive,\n" for i in range(n)))


def test_refresh_replaces_database(monkeypatch, isolated_db):
    monkeypatch.setattr(
        plane_alert,
        "fetch_with_curl",
        lambda url, timeout: SimpleNamespace(status_code=200, text=_live_rows(10500)),
    )
    assert isolated_db.refresh_plane_alert_db() == 10500
    assert len(isolated_db._PLANE_ALERT_DB) == 10500


@pytest.mark.parametrize("status,rows", [(500, 10500), (200, 3)])
def test_refresh_keeps_database_on_bad_download(monkeypatch, isolated_db, status, rows):
    isolated_db._install_plane_alert_db({"AAAAAA": {"tags": []}})
    monkeypatch.setattr(
        plane_alert,
        "fetch_with_curl",
        lambda url, timeout: SimpleNamespace(status_code=status, text=_live_rows(rows)),
    )
    with pytest.raises(RuntimeError):
        isolated_db.refresh_plane_alert_db()
    assert list(isolated_db._PLANE_ALERT_DB) == ["AAAAAA"]


def test_catalog_lists_tracked_vocabulary_and_source():
    catalog = plane_alert.tracked_catalog()
    assert "Celebrity" in catalog["categories"]
    assert catalog["operators"] == sorted(set(catalog["operators"]))
    assert "Michael Dell" in catalog["operators"]
    assert catalog["source"]["license"] == "ODbL 1.0"
    assert "csv_url" not in catalog["source"]


def test_catalog_endpoint_serves_catalog():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from limiter import limiter
    from routers.tracked import router

    app = FastAPI()
    app.state.limiter = limiter
    app.include_router(router)
    body = TestClient(app).get("/api/tracked/catalog").json()
    assert body["source"]["name"].startswith("plane-alert-db")
    assert "Celebrity" in body["categories"]
