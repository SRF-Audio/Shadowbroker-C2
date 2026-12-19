import logging
import os
import threading
from datetime import date

from services.network_utils import fetch_with_curl

logger = logging.getLogger(__name__)

NOAA_URL = "https://www.ngdc.noaa.gov/geomag-web/calculators/calculateDeclination"
KEY_ENV = "NOAA_GEOMAG_KEY"
MAX_CACHE_ENTRIES = 65000

_cache: dict[tuple[int, int, str], float] = {}
_lock = threading.Lock()


def is_configured() -> bool:
    return bool(os.environ.get(KEY_ENV, "").strip())


def _cache_key(lat: float, lng: float, day: date) -> tuple[int, int, str]:
    return round(lat), round(lng), day.isoformat()


def _fetch(lat: float, lng: float, day: date) -> float | None:
    params = (
        f"lat1={lat}&lon1={lng}&model=WMM&resultFormat=json"
        f"&startYear={day.year}&startMonth={day.month}&startDay={day.day}"
        f"&key={os.environ.get(KEY_ENV, '').strip()}"
    )
    try:
        response = fetch_with_curl(f"{NOAA_URL}?{params}", timeout=10)
        if response.status_code != 200:
            logger.warning("NOAA declination HTTP %s", response.status_code)
            return None
        return float(response.json()["result"][0]["declination"])
    except (KeyError, IndexError, TypeError, ValueError, OSError) as exc:
        logger.warning("NOAA declination lookup failed: %s", type(exc).__name__)
        return None


def get_declination(lat: float, lng: float, day: date | None = None) -> dict:
    """Magnetic declination in degrees east of true north, cached per whole degree per day.

    Returns available=False when no key is configured or NOAA cannot answer, so
    callers can switch the magnetic option off instead of showing a stale value.
    """
    if not is_configured():
        return {"available": False, "reason": "not_configured"}
    day = day or date.today()
    key = _cache_key(lat, lng, day)
    with _lock:
        cached = _cache.get(key)
    if cached is None:
        value = _fetch(float(key[0]), float(key[1]), day)
        if value is None:
            return {"available": False, "reason": "upstream_unavailable"}
        with _lock:
            if len(_cache) >= MAX_CACHE_ENTRIES:
                _cache.clear()
            _cache[key] = value
        cached = value
    return {
        "available": True,
        "declination_deg": cached,
        "date": day.isoformat(),
        "model": "WMM",
        "source": "NOAA NCEI geomag-web",
    }


def clear_cache_for_tests() -> None:
    with _lock:
        _cache.clear()
