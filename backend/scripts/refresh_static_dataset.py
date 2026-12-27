"""Rebuild a bundled static dataset from its pinned upstream source.

Usage:
    python backend/scripts/refresh_static_dataset.py airports [--ref <commit>]

Without --ref the manifest's pinned version is rebuilt, which must reproduce the
committed file byte for byte. With --ref the dataset moves to that upstream
commit; review the diff and commit the new file together with the manifest.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
import urllib.request
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from services.static_datasets import (
    DATASETS_DIR,
    MANIFEST_PATH,
    read_manifest,
    sha256_of,
)

AIRPORTS_URL = "https://raw.githubusercontent.com/davidmegginson/ourairports-data/{ref}/airports.csv"


def build_airports(text: str) -> list[dict[str, Any]]:
    airports = []
    for row in csv.DictReader(io.StringIO(text)):
        if row["type"] == "large_airport" and row["iata_code"]:
            airports.append(
                {
                    "id": row["ident"],
                    "name": row["name"],
                    "iata": row["iata_code"],
                    "lat": float(row["latitude_deg"]),
                    "lng": float(row["longitude_deg"]),
                    "type": "airport",
                }
            )
    airports.sort(key=lambda item: item["id"])
    return airports


def build_airport_elevations(text: str) -> list[list[float]]:
    rows = []
    for row in csv.DictReader(io.StringIO(text)):
        if row["type"] in ("large_airport", "medium_airport") and row["elevation_ft"]:
            rows.append(
                [float(row["latitude_deg"]), float(row["longitude_deg"]), float(row["elevation_ft"])]
            )
    rows.sort()
    return rows


BUILDERS: dict[str, tuple[str, Callable[[str], list[Any]]]] = {
    "airports": (AIRPORTS_URL, build_airports),
    "airport_elevations": (AIRPORTS_URL, build_airport_elevations),
}


def serialize(records: list[Any]) -> str:
    return json.dumps(records, ensure_ascii=False, indent=1) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", choices=sorted(BUILDERS))
    parser.add_argument("--ref")
    args = parser.parse_args()

    manifest = read_manifest()
    entry = manifest[args.dataset]
    ref = args.ref or entry["version"]
    url_template, builder = BUILDERS[args.dataset]
    url = url_template.format(ref=ref)

    request = urllib.request.Request(
        url, headers={"User-Agent": "shadowbroker-dataset-refresh"}
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        text = response.read().decode("utf-8-sig")

    records = builder(text)
    path = DATASETS_DIR / entry["file"]
    path.write_text(serialize(records), encoding="utf-8")

    entry.update(
        {
            "version": ref,
            "source_url": url,
            "sha256": sha256_of(path),
            "records": len(records),
        }
    )
    MANIFEST_PATH.write_text(serialize(list(manifest.values())), encoding="utf-8")
    print(f"{args.dataset}: {len(records)} records, sha256 {entry['sha256']}")


if __name__ == "__main__":
    main()
