"""ICAO aircraft type designators: exact type code -> name, engine class, wake class.

The type table is Mictronics' aircraft type list (Open Data Commons Attribution
License), fetched at runtime and never bundled. Lookups are exact on the type
code; nothing here matches by pattern.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Any

import requests

from services.periodic_trim import release_free_memory

logger = logging.getLogger(__name__)

AIRCRAFT_TYPES_URL = (
    "https://raw.githubusercontent.com/Mictronics/readsb-protobuf/dev/webapp/src/db/types.json"
)
_REFRESH_INTERVAL_S = 24 * 3600
_DOWNLOAD_TIMEOUT_S = 60
_HELICOPTER_PREFIX = "H"
_TILTROTOR_PREFIX = "R"
_PROPULSION_CLASSES = {"P": "piston", "T": "turboprop", "J": "jet", "E": "electric"}
_PROPULSION_INDEX = 2
_ROTORCRAFT_EMITTER_CATEGORY = "A7"
_lock = threading.RLock()
_types_by_code: dict[str, tuple[str, str, str]] = {}
_last_refresh = 0.0


def _user_agent() -> str:
    from services.network_utils import outbound_user_agent

    return outbound_user_agent("aircraft-types")


def parse_types(payload: Any) -> dict[str, tuple[str, str, str]]:
    if not isinstance(payload, dict):
        raise ValueError("aircraft type table is not an object")
    types: dict[str, tuple[str, str, str]] = {}
    for code, row in payload.items():
        if not isinstance(code, str) or not isinstance(row, list) or not row:
            continue
        name = str(row[0]).strip()
        if not name:
            continue
        engine_class = str(row[1]).strip() if len(row) > 1 else ""
        wake = str(row[2]).strip() if len(row) > 2 else ""
        types[code.strip().upper()] = (name, engine_class, wake)
    if not types:
        raise ValueError("aircraft type table is empty")
    return types


def refresh_aircraft_types(force: bool = False) -> bool:
    """Fetch the type table; a failed fetch keeps the last good table.

    Returns True when a fetch was attempted, False when the table is still fresh.
    """
    global _types_by_code, _last_refresh

    with _lock:
        if not force and _types_by_code and (time.time() - _last_refresh) < _REFRESH_INTERVAL_S:
            return False
    try:
        response = requests.get(
            AIRCRAFT_TYPES_URL,
            timeout=_DOWNLOAD_TIMEOUT_S,
            headers={"User-Agent": _user_agent()},
        )
        response.raise_for_status()
        types = parse_types(response.json())
    except (requests.RequestException, OSError, ValueError) as exc:
        logger.warning("aircraft type table refresh failed: %s", exc)
        return True
    with _lock:
        _types_by_code = types
        _last_refresh = time.time()
    release_free_memory()
    logger.info("aircraft type table refreshed: %d types", len(types))
    return True


def classify_engine_class(engine_class: str) -> str:
    """Aircraft class from an ICAO Doc 8643 description such as ``L2J``.

    The first character is the aircraft type (H helicopter, R tiltrotor) and
    the third is the engine type (P piston, T turboprop or turboshaft, J jet).
    """
    code = (engine_class or "").strip().upper()
    if code.startswith(_HELICOPTER_PREFIX):
        return "helicopter"
    if code.startswith(_TILTROTOR_PREFIX):
        return "tiltrotor"
    return _PROPULSION_CLASSES.get(code[_PROPULSION_INDEX : _PROPULSION_INDEX + 1], "other")


def is_helicopter_type(type_code: str) -> bool:
    record = lookup_type(type_code)
    return bool(record) and record["aircraft_class"] == "helicopter"


def lookup_type(type_code: str) -> dict[str, str] | None:
    key = (type_code or "").strip().upper()
    if not key:
        return None
    with _lock:
        entry = _types_by_code.get(key)
    if not entry:
        return None
    name, engine_class, wake = entry
    return {
        "type_code": key,
        "type_name": name,
        "engine_class": engine_class,
        "wake_category": wake,
        "aircraft_class": classify_engine_class(engine_class),
    }


_FEED_MILITARY_BIT = 1
_UNKNOWN_TYPES = {"", "UNKNOWN", "N/A"}


def describe_aircraft(
    icao24: str,
    feed_type: str = "",
    feed_db_flags: Any = None,
    feed_registration: str = "",
    feed_category: str = "",
) -> dict[str, Any]:
    """Resolved identity fields for one aircraft.

    Order of trust: the live feed's own values, then the airframe table, then
    unknown. Type names come only from an exact type code match.
    """
    from services.fetchers.aircraft_database import lookup_aircraft
    from services.fetchers.aircraft_type_articles import lookup_type_article

    airframe = lookup_aircraft(icao24) or {}
    feed_code = str(feed_type or "").strip().upper()
    type_code = feed_code if feed_code not in _UNKNOWN_TYPES else airframe.get("typecode", "")
    record = lookup_type(type_code)
    if record:
        type_name = record["type_name"]
    elif type_code == airframe.get("typecode", ""):
        type_name = airframe.get("model", "")
    else:
        type_name = ""
    if isinstance(feed_db_flags, int) and not isinstance(feed_db_flags, bool):
        is_military = bool(feed_db_flags & _FEED_MILITARY_BIT)
    else:
        is_military = bool(airframe.get("military", False))
    aircraft_class = record["aircraft_class"] if record else ""
    if str(feed_category or "").strip().upper() == _ROTORCRAFT_EMITTER_CATEGORY:
        aircraft_class = "helicopter"
    registration = str(feed_registration or "").strip().upper()
    if registration in _UNKNOWN_TYPES:
        registration = airframe.get("registration", "")
    return {
        "type_code": type_code,
        "type_name": type_name,
        "type_article_url": lookup_type_article(type_code),
        "aircraft_class": aircraft_class,
        "is_military": is_military,
        "photo_key": registration or str(icao24 or "").strip().lower(),
    }


def aircraft_types_status() -> dict[str, Any]:
    with _lock:
        return {"last_refresh": _last_refresh, "types": len(_types_by_code)}
