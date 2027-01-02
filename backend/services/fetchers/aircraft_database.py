"""Airframe database: ICAO24 hex -> ICAO type code, registration, military flag.

The tar1090-db aircraft table (maintained by wiedehopf, built on the Mictronics
aircraft database, published under the Open Data Commons Attribution License)
is fetched at runtime and never bundled. One semicolon delimited row per
aircraft: hex, registration, type code, flag characters, long name, year,
owner. The first flag character marks a military airframe.
"""

from __future__ import annotations

import gzip
import logging
import threading
import time
from typing import Any

import requests

from services.periodic_trim import release_free_memory


def _aircraft_db_user_agent() -> str:
    from services.network_utils import outbound_user_agent
    return outbound_user_agent("aircraft-database")

logger = logging.getLogger(__name__)

AIRCRAFT_DB_URL = "https://raw.githubusercontent.com/wiedehopf/tar1090-db/csv/aircraft.csv.gz"
_REFRESH_INTERVAL_S = 24 * 3600
_DOWNLOAD_TIMEOUT_S = 600
_MILITARY_FLAG_INDEX = 0
_lock = threading.RLock()
_aircraft_by_hex: dict[str, tuple[str, str, str, bool]] = {}
_FIELDS = ("typecode", "model", "registration")
_last_refresh = 0.0
_in_progress = False


def _stream_csv_index(url: str) -> dict[str, tuple[str, str, str, bool]]:
    with requests.get(
        url,
        timeout=_DOWNLOAD_TIMEOUT_S,
        stream=True,
        headers={"User-Agent": _aircraft_db_user_agent()},
    ) as response:
        response.raise_for_status()
        response.raw.decode_content = False
        index: dict[str, tuple[str, str, str, bool]] = {}
        pool: dict[str, str] = {}

        def shared(value: str) -> str:
            return pool.setdefault(value, value)

        with gzip.GzipFile(fileobj=response.raw) as handle:
            for raw_line in handle:
                columns = raw_line.decode("utf-8", errors="replace").rstrip("\r\n").split(";")
                if len(columns) < 5:
                    continue
                hex_code = columns[0].strip().lower()
                if not hex_code or hex_code == "000000":
                    continue
                typecode = columns[2].strip().upper()
                model = columns[4].strip()
                if not (typecode or model):
                    continue
                flags = columns[3].strip()
                military = len(flags) > _MILITARY_FLAG_INDEX and flags[_MILITARY_FLAG_INDEX] == "1"
                index[hex_code] = (
                    shared(typecode),
                    shared(model),
                    columns[1].strip().upper(),
                    military,
                )
    return index


def refresh_aircraft_database(force: bool = False) -> bool:
    """Download the tar1090-db aircraft table and rebuild the index.

    Returns True if a refresh was attempted, False if skipped because the cache
    is still fresh or another refresh is in flight. A failed refresh keeps the
    last good index.
    """
    global _aircraft_by_hex, _last_refresh, _in_progress

    now = time.time()
    with _lock:
        if _in_progress:
            return False
        if not force and (now - _last_refresh) < _REFRESH_INTERVAL_S and _aircraft_by_hex:
            return False
        _in_progress = True

    try:
        started = time.time()
        index = _stream_csv_index(AIRCRAFT_DB_URL)
        with _lock:
            _aircraft_by_hex = index
            _last_refresh = time.time()
        count = len(index)
        del index
        release_free_memory()
        logger.info(
            "aircraft database refreshed in %.1fs: %d aircraft",
            time.time() - started,
            count,
        )
        return True
    except (requests.RequestException, OSError, ValueError, EOFError) as exc:
        logger.warning("aircraft database refresh failed: %s", exc)
        return True
    finally:
        with _lock:
            _in_progress = False


def lookup_aircraft(icao24: str) -> dict[str, Any] | None:
    """Return the metadata record for an ICAO24 hex code, or None."""
    key = (icao24 or "").strip().lower()
    if not key:
        return None
    with _lock:
        entry = _aircraft_by_hex.get(key)
    if not entry:
        return None
    record = {field: value for field, value in zip(_FIELDS, entry) if value}
    record["military"] = entry[3]
    return record


def lookup_aircraft_type(icao24: str) -> str:
    """Return the ICAO type code (e.g. 'B738', 'GLF4') or '' if unknown."""
    entry = lookup_aircraft(icao24)
    if not entry:
        return ""
    return entry.get("typecode", "")


def aircraft_database_status() -> dict[str, Any]:
    with _lock:
        return {
            "last_refresh": _last_refresh,
            "aircraft": len(_aircraft_by_hex),
            "in_progress": _in_progress,
        }
