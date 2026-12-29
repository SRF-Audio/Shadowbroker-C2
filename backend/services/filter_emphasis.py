import re

from services.config import get_settings

_HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
_FALLBACK_COLOR = "#e879f9"


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def get_filter_emphasis_config() -> dict:
    settings = get_settings()
    min_zoom = _clamp(float(settings.FILTER_FIT_MIN_ZOOM), 0.0, 22.0)
    max_zoom = _clamp(float(settings.FILTER_FIT_MAX_ZOOM), min_zoom, 22.0)
    color = str(settings.FILTER_HIGHLIGHT_COLOR).strip()
    if not _HEX_COLOR.match(color):
        color = _FALLBACK_COLOR
    return {
        "fit": {
            "enabled": bool(settings.FILTER_FIT_ENABLED),
            "margin_px": int(_clamp(settings.FILTER_FIT_MARGIN_PX, 0, 400)),
            "min_zoom": min_zoom,
            "max_zoom": max_zoom,
            "duration_ms": int(_clamp(settings.FILTER_FIT_DURATION_MS, 0, 10000)),
        },
        "highlight": {
            "enabled": bool(settings.FILTER_HIGHLIGHT_ENABLED),
            "color": color,
            "width_px": _clamp(float(settings.FILTER_HIGHLIGHT_WIDTH_PX), 0.0, 20.0),
            "radius_px": _clamp(float(settings.FILTER_HIGHLIGHT_RADIUS_PX), 2.0, 60.0),
            "opacity": _clamp(float(settings.FILTER_HIGHLIGHT_OPACITY), 0.0, 1.0),
        },
    }
