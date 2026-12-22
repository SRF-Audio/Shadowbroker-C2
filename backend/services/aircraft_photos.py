"""Photo of one exact airframe, looked up by ICAO24 hex on the Planespotters.net API.

Planespotters requires a contact URL or email in the User-Agent of server
requests and asks that each photo credit its photographer and link back to
the photo page. Both are carried in the result.
"""

from __future__ import annotations

import logging
import os
import re
import threading
import time
from typing import Any

import requests

logger = logging.getLogger(__name__)

PHOTO_API_URL = "https://api.planespotters.net/pub/photos/hex/"
DEFAULT_CONTACT = "https://github.com/SRF-Audio/ShadowBroker-C2"
_TIMEOUT_S = 6
_HIT_TTL_S = 24 * 3600
_MISS_TTL_S = 3600
_CACHE_MAX = 4096
_HEX = re.compile(r"^[0-9a-f]{6}$")
_lock = threading.Lock()
_cache: dict[str, tuple[float, dict[str, str] | None]] = {}


def _user_agent() -> str:
    from services.network_utils import outbound_user_agent

    contact = (os.environ.get("PLANESPOTTERS_CONTACT") or "").strip() or DEFAULT_CONTACT
    return f"{outbound_user_agent('planespotters')} (+{contact})"


def parse_photo(payload: Any) -> dict[str, str] | None:
    photos = payload.get("photos") if isinstance(payload, dict) else None
    if not isinstance(photos, list) or not photos or not isinstance(photos[0], dict):
        return None
    first = photos[0]
    thumb = first.get("thumbnail_large") or first.get("thumbnail") or {}
    src = thumb.get("src") if isinstance(thumb, dict) else None
    link = first.get("link")
    if not isinstance(src, str) or not isinstance(link, str):
        return None
    return {
        "image_url": src,
        "page_url": link,
        "photographer": str(first.get("photographer") or ""),
    }


def lookup_photo(icao24: str) -> dict[str, str] | None:
    key = (icao24 or "").strip().lower()
    if not _HEX.match(key):
        return None
    now = time.time()
    with _lock:
        cached = _cache.get(key)
        if cached and cached[0] > now:
            return cached[1]
    try:
        response = requests.get(
            PHOTO_API_URL + key,
            timeout=_TIMEOUT_S,
            headers={"User-Agent": _user_agent()},
        )
        response.raise_for_status()
        photo = parse_photo(response.json())
    except (requests.RequestException, ValueError) as exc:
        logger.warning("aircraft photo lookup failed for %s: %s", key, exc)
        return None
    with _lock:
        if len(_cache) >= _CACHE_MAX:
            _cache.pop(next(iter(_cache)))
        _cache[key] = (now + (_HIT_TTL_S if photo else _MISS_TTL_S), photo)
    return photo
