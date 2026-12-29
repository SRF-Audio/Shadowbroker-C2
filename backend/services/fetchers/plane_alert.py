"""Plane-Alert DB — load and enrich aircraft with tracked metadata."""

import csv
import io
import json
import logging
import os
import threading

from services.network_utils import fetch_with_curl

logger = logging.getLogger("services.data_fetcher")
_CATEGORY_COLOR: dict[str, str] = {
    "USAF": "yellow",
    "Other Air Forces": "yellow",
    "Toy Soldiers": "yellow",
    "Oxcart": "yellow",
    "United States Navy": "yellow",
    "GAF": "yellow",
    "Hired Gun": "yellow",
    "United States Marine Corps": "yellow",
    "Gunship": "yellow",
    "RAF": "yellow",
    "Other Navies": "yellow",
    "Special Forces": "yellow",
    "Zoomies": "yellow",
    "Royal Navy Fleet Air Arm": "yellow",
    "Army Air Corps": "yellow",
    "Aerobatic Teams": "yellow",
    "UAV": "yellow",
    "Ukraine": "yellow",
    "Nuclear": "yellow",
    "Flying Doctors": "#32cd32",
    "Aerial Firefighter": "#32cd32",
    "Coastguard": "#32cd32",
    "Police Forces": "blue",
    "Governments": "blue",
    "Quango": "blue",
    "UK National Police Air Service": "blue",
    "CAP": "blue",
    "PIA": "black",
    "Dictator Alert": "red",
    "Da Comrade": "red",
    "Oligarch": "red",
    "Head of State": "#ff1493",
    "Royal Aircraft": "#ff1493",
    "Don't you know who I am?": "#ff1493",
    "Bizjets": "#ff1493",
    "Vanity Plate": "#ff1493",
    "Football": "#ff1493",
    "As Seen on TV": "orange",
    "Joe Cool": "orange",
    "Climate Crisis": "white",
    "Historic": "purple",
    "Jump Johnny Jump": "purple",
    "Ptolemy would be proud": "purple",
    "Distinctive": "purple",
    "Dogs with Jobs": "purple",
    "You came here in that thing?": "purple",
    "Big Hello": "purple",
    "Watch Me Fly": "purple",
    "Perfectly Serviceable Aircraft": "purple",
    "Jesus he Knows me": "purple",
    "Gas Bags": "purple",
    "Radiohead": "purple",
}


def _category_to_color(cat: str) -> str:
    """O(1) exact lookup. Unknown categories default to purple."""
    return _CATEGORY_COLOR.get(cat, "purple")


PLANE_ALERT_SOURCE = {
    "name": "plane-alert-db (sdr-enthusiasts)",
    "url": "https://github.com/sdr-enthusiasts/plane-alert-db",
    "csv_url": "https://raw.githubusercontent.com/sdr-enthusiasts/plane-alert-db/main/plane-alert-db.csv",
    "license": "ODbL 1.0",
    "license_url": "https://opendatacommons.org/licenses/odbl/1-0/",
}
_BUNDLED_CSV = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "data",
    "plane_alert_db.csv",
)
_TAG_COLUMNS = ("$Tag 1", "$#Tag 2", "$#Tag 3")
_MIN_LIVE_ROWS = 10000
_DB_LOCK = threading.Lock()
_PLANE_ALERT_DB: dict = {}
_POTUS_FLEET: dict[str, dict] = {
    "ADFDF8": {
        "color": "#ff1493",
        "operator": "Air Force One (82-8000)",
        "category": "Head of State",
        "wiki": "Air_Force_One",
        "fleet": "AF1",
    },
    "ADFDF9": {
        "color": "#ff1493",
        "operator": "Air Force One (92-9000)",
        "category": "Head of State",
        "wiki": "Air_Force_One",
        "fleet": "AF1",
    },
    "ADFEB7": {
        "color": "blue",
        "operator": "Air Force Two (98-0001)",
        "category": "Governments",
        "wiki": "Air_Force_Two",
        "fleet": "AF2",
    },
    "ADFEB8": {
        "color": "blue",
        "operator": "Air Force Two (98-0002)",
        "category": "Governments",
        "wiki": "Air_Force_Two",
        "fleet": "AF2",
    },
    "ADFEB9": {
        "color": "blue",
        "operator": "Air Force Two (99-0003)",
        "category": "Governments",
        "wiki": "Air_Force_Two",
        "fleet": "AF2",
    },
    "ADFEBA": {
        "color": "blue",
        "operator": "Air Force Two (99-0004)",
        "category": "Governments",
        "wiki": "Air_Force_Two",
        "fleet": "AF2",
    },
    "AE4AE6": {
        "color": "blue",
        "operator": "Air Force Two (09-0015)",
        "category": "Governments",
        "wiki": "Air_Force_Two",
        "fleet": "AF2",
    },
    "AE4AE8": {
        "color": "blue",
        "operator": "Air Force Two (09-0016)",
        "category": "Governments",
        "wiki": "Air_Force_Two",
        "fleet": "AF2",
    },
    "AE4AEA": {
        "color": "blue",
        "operator": "Air Force Two (09-0017)",
        "category": "Governments",
        "wiki": "Air_Force_Two",
        "fleet": "AF2",
    },
    "AE4AEC": {
        "color": "blue",
        "operator": "Air Force Two (19-0018)",
        "category": "Governments",
        "wiki": "Air_Force_Two",
        "fleet": "AF2",
    },
    "AE0865": {
        "color": "#ff1493",
        "operator": "Marine One (VH-3D)",
        "category": "Head of State",
        "wiki": "Marine_One",
        "fleet": "M1",
    },
    "AE5E76": {
        "color": "#ff1493",
        "operator": "Marine One (VH-92A)",
        "category": "Head of State",
        "wiki": "Marine_One",
        "fleet": "M1",
    },
    "AE5E77": {
        "color": "#ff1493",
        "operator": "Marine One (VH-92A)",
        "category": "Head of State",
        "wiki": "Marine_One",
        "fleet": "M1",
    },
    "AE5E79": {
        "color": "#ff1493",
        "operator": "Marine One (VH-92A)",
        "category": "Head of State",
        "wiki": "Marine_One",
        "fleet": "M1",
    },
}


def _parse_plane_alert_csv(text: str) -> dict[str, dict]:
    db: dict[str, dict] = {}
    for row in csv.DictReader(io.StringIO(text)):
        icao_hex = (row.get("$ICAO") or "").strip().upper()
        if not icao_hex:
            continue
        category = (row.get("Category") or "").strip()
        info = {
            "registration": (row.get("$Registration") or "").strip(),
            "operator": (row.get("$Operator") or "").strip(),
            "ac_type": (row.get("$Type") or "").strip(),
            "category": category,
            "cmpg": (row.get("#CMPG") or "").strip(),
            "tags": [
                tag
                for tag in ((row.get(col) or "").strip() for col in _TAG_COLUMNS)
                if tag
            ],
            "link": (row.get("$#Link") or "").strip(),
            "color": _category_to_color(category),
        }
        override = _POTUS_FLEET.get(icao_hex)
        if override:
            info["color"] = override["color"]
            info["operator"] = override["operator"]
            info["category"] = override["category"]
            info["wiki"] = override.get("wiki", "")
            info["potus_fleet"] = override.get("fleet", "")
        db[icao_hex] = info
    return db


def _install_plane_alert_db(db: dict[str, dict]) -> None:
    global _PLANE_ALERT_DB
    with _DB_LOCK:
        _PLANE_ALERT_DB = db


def _load_bundled_plane_alert_db() -> None:
    try:
        with open(_BUNDLED_CSV, "r", encoding="utf-8", newline="") as fh:
            db = _parse_plane_alert_csv(fh.read())
    except (IOError, OSError, UnicodeDecodeError, csv.Error) as e:
        logger.error(f"Failed to load bundled Plane-Alert DB: {e}")
        return
    _install_plane_alert_db(db)
    logger.info(f"Plane-Alert DB loaded from bundled snapshot: {len(db)} aircraft")


def refresh_plane_alert_db() -> int:
    """Replace the in-memory database with the live community CSV.

    A failed or implausibly small download leaves the current database untouched.
    """
    response = fetch_with_curl(PLANE_ALERT_SOURCE["csv_url"], timeout=60)
    if response.status_code != 200:
        raise RuntimeError(f"Plane-Alert CSV returned HTTP {response.status_code}")
    db = _parse_plane_alert_csv(response.text)
    if len(db) < _MIN_LIVE_ROWS:
        raise RuntimeError(f"Plane-Alert CSV has only {len(db)} rows")
    _install_plane_alert_db(db)
    logger.info(f"Plane-Alert DB refreshed from source: {len(db)} aircraft")
    return len(db)


_load_bundled_plane_alert_db()


def enrich_with_plane_alert(flight: dict) -> dict:
    """If flight's icao24 is in the Plane-Alert DB, add alert metadata."""
    icao = flight.get("icao24", "").strip().upper()
    info = _PLANE_ALERT_DB.get(icao) if icao else None
    if info:
        flight["alert_category"] = info["category"]
        flight["alert_color"] = info["color"]
        flight["alert_operator"] = info["operator"]
        flight["alert_type"] = info["ac_type"]
        flight["alert_tags"] = list(info["tags"])
        flight["alert_link"] = info["link"]
        flight["alert_military"] = info["cmpg"] == "Mil"
        if info.get("wiki"):
            flight["alert_wiki"] = info["wiki"]
        if info.get("potus_fleet"):
            flight["potus_fleet"] = info["potus_fleet"]
        if info["registration"]:
            flight["registration"] = info["registration"]
    return flight


_TRACKED_NAMES_DB: dict = {}


def _load_tracked_names():
    global _TRACKED_NAMES_DB
    json_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
        "data",
        "tracked_names.json",
    )
    if not os.path.exists(json_path):
        return
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            for name, info in data.get("details", {}).items():
                cat = info.get("category", "Other")
                socials = info.get("socials")
                for reg in info.get("registrations", []):
                    reg_clean = reg.strip().upper()
                    if reg_clean:
                        entry = {"name": name, "category": cat}
                        if socials:
                            entry["socials"] = socials
                        _TRACKED_NAMES_DB[reg_clean] = entry
        logger.info(f"Tracked Names DB loaded: {len(_TRACKED_NAMES_DB)} registrations")
    except (IOError, OSError, json.JSONDecodeError, ValueError, KeyError) as e:
        logger.error(f"Failed to load Tracked Names DB: {e}")


_load_tracked_names()


def tracked_catalog() -> dict:
    """Filter vocabulary for tracked aircraft, derived from the loaded databases."""
    categories = {info["category"] for info in _TRACKED_NAMES_DB.values()}
    names = {info["name"] for info in _TRACKED_NAMES_DB.values()}
    return {
        "categories": sorted(categories),
        "operators": sorted(names),
        "source": {
            key: PLANE_ALERT_SOURCE[key]
            for key in ("name", "url", "license", "license_url")
        },
    }


def enrich_with_tracked_names(flight: dict) -> dict:
    """If flight's registration matches our Excel extraction, tag it as tracked."""
    icao = flight.get("icao24", "").strip().upper()
    if icao in _POTUS_FLEET:
        return flight

    reg = flight.get("registration", "").strip().upper()
    callsign = flight.get("callsign", "").strip().upper()

    match = None
    if reg and reg in _TRACKED_NAMES_DB:
        match = _TRACKED_NAMES_DB[reg]
    elif callsign and callsign in _TRACKED_NAMES_DB:
        match = _TRACKED_NAMES_DB[callsign]

    if match:
        name = match["name"]
        flight["alert_operator"] = name
        flight["alert_category"] = match["category"]
        if match.get("socials"):
            flight["alert_socials"] = match["socials"]

        name_lower = name.lower()
        is_gov = any(
            w in name_lower
            for w in [
                "state of ",
                "government",
                "republic",
                "ministry",
                "department",
                "federal",
                "cia",
            ]
        )
        is_law = any(
            w in name_lower
            for w in [
                "police",
                "marshal",
                "sheriff",
                "douane",
                "customs",
                "patrol",
                "gendarmerie",
                "guardia",
                "law enforcement",
            ]
        )
        is_med = any(
            w in name_lower
            for w in [
                "fire",
                "bomberos",
                "ambulance",
                "paramedic",
                "medevac",
                "rescue",
                "hospital",
                "medical",
                "lifeflight",
            ]
        )

        if is_gov or is_law:
            flight["alert_color"] = "blue"
        elif is_med:
            flight["alert_color"] = "#32cd32"
        elif match.get("category") == "Oligarch":
            flight["alert_color"] = "red"
        elif match.get("category") in {"Royal", "Celebrity", "People"}:
            flight["alert_color"] = "#ff1493"
        elif "alert_color" not in flight:
            flight["alert_color"] = "pink"

    return flight
