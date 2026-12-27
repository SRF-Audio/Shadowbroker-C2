import hashlib
import json

import pytest

from scripts import refresh_static_dataset as refresh
from services import static_datasets
from services.fetchers import geo


def _write_dataset(directory, items, **overrides):
    payload = json.dumps(items).encode()
    (directory / "sample.json").write_bytes(payload)
    entry = {
        "id": "sample",
        "file": "sample.json",
        "sha256": hashlib.sha256(payload).hexdigest(),
        "records": len(items),
    }
    entry.update(overrides)
    (directory / "manifest.json").write_text(json.dumps([entry]))


@pytest.fixture(autouse=True)
def fresh_cache():
    static_datasets.clear_cache()
    yield
    static_datasets.clear_cache()


def test_load_returns_records_when_hash_and_count_match(tmp_path):
    _write_dataset(tmp_path, [{"a": 1}, {"a": 2}])
    assert static_datasets.load("sample", tmp_path) == [{"a": 1}, {"a": 2}]


def test_load_rejects_file_that_differs_from_manifest_hash(tmp_path):
    _write_dataset(tmp_path, [{"a": 1}])
    (tmp_path / "sample.json").write_text(json.dumps([{"a": 999}]))
    with pytest.raises(static_datasets.DatasetError, match="integrity"):
        static_datasets.load("sample", tmp_path)


def test_load_rejects_record_count_mismatch(tmp_path):
    _write_dataset(tmp_path, [{"a": 1}], records=5)
    with pytest.raises(static_datasets.DatasetError, match="manifest says 5"):
        static_datasets.load("sample", tmp_path)


def test_load_rejects_unknown_dataset(tmp_path):
    _write_dataset(tmp_path, [])
    with pytest.raises(static_datasets.DatasetError, match="unknown dataset"):
        static_datasets.load("missing", tmp_path)


def test_load_rejects_missing_file(tmp_path):
    _write_dataset(tmp_path, [{"a": 1}])
    (tmp_path / "sample.json").unlink()
    with pytest.raises(static_datasets.DatasetError, match="missing"):
        static_datasets.load("sample", tmp_path)


def test_bundled_manifest_entries_load_and_carry_provenance():
    manifest = static_datasets.read_manifest()
    assert manifest
    for dataset_id, entry in manifest.items():
        for field in ("source_url", "version", "license", "attribution"):
            assert entry[field], f"{dataset_id} missing {field}"
        assert entry["version"] in entry["source_url"]
        assert len(static_datasets.load(dataset_id)) == entry["records"]


def test_bundled_airports_rebuild_deterministically_from_builder():
    csv_text = (
        "id,ident,type,name,latitude_deg,longitude_deg,iata_code\n"
        "1,KZZZ,large_airport,Zed Intl,10.5,-20.25,ZZZ\n"
        "2,KAAA,large_airport,Alpha Intl,1.0,2.0,AAA\n"
        "3,KSML,small_airport,Small Strip,3.0,4.0,SML\n"
        "4,KNOC,large_airport,No Code,5.0,6.0,\n"
    )
    assert refresh.build_airports(csv_text) == [
        {
            "id": "KAAA",
            "name": "Alpha Intl",
            "iata": "AAA",
            "lat": 1.0,
            "lng": 2.0,
            "type": "airport",
        },
        {
            "id": "KZZZ",
            "name": "Zed Intl",
            "iata": "ZZZ",
            "lat": 10.5,
            "lng": -20.25,
            "type": "airport",
        },
    ]


def test_fetch_airports_fills_cache_from_bundled_dataset(monkeypatch):
    monkeypatch.setattr(geo, "cached_airports", [])
    geo.fetch_airports()
    assert len(geo.cached_airports) == static_datasets.describe("airports")["records"]
    assert {"DEN", "JFK"} <= {a["iata"] for a in geo.cached_airports}
