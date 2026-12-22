"""Compact per-aircraft breadcrumb storage.

Intent: hold the accumulated trail of every tracked aircraft in flat typed
arrays instead of nested lists of boxed floats, so memory stays flat and small
at tens of thousands of aircraft.
"""

from __future__ import annotations

from array import array
from typing import Callable

_FIELDS = 4


class FlightTrailStore:
    def __init__(self, max_points: int) -> None:
        self._max_points = max_points
        self._points: dict[str, array] = {}
        self._last_seen: dict[str, float] = {}

    def __len__(self) -> int:
        return len(self._points)

    def touch(self, hex_id: str, now_ts: float) -> None:
        self._points.setdefault(hex_id, array("d"))
        self._last_seen[hex_id] = now_ts

    def last_point_ts(self, hex_id: str) -> float:
        points = self._points.get(hex_id)
        return points[-1] if points else 0

    def last_position(self, hex_id: str) -> tuple[float, float] | None:
        points = self._points.get(hex_id)
        if not points:
            return None
        return points[-_FIELDS], points[-_FIELDS + 1]

    def append(self, hex_id: str, lat: float, lng: float, alt: float, ts: float) -> None:
        points = self._points.setdefault(hex_id, array("d"))
        points.extend((lat, lng, alt, ts))
        limit = self._max_points * _FIELDS
        if len(points) > limit:
            self._points[hex_id] = points[-limit:]

    def points(self, hex_id: str, limit: int | None = None) -> list[list[float]]:
        flat = self._points.get(hex_id)
        if not flat:
            return []
        count = len(flat) // _FIELDS
        start = 0 if limit is None else max(0, count - limit)
        return [list(flat[i * _FIELDS:(i + 1) * _FIELDS]) for i in range(start, count)]

    def point_count(self, hex_id: str) -> int:
        return len(self._points.get(hex_id, ())) // _FIELDS

    def replace(self, hex_id: str, points: list[list[float]], last_seen: float) -> None:
        flat = array("d")
        for point in points:
            flat.extend(point)
        self._points[hex_id] = flat
        self._last_seen[hex_id] = last_seen

    def prune(self, now_ts: float, ttl_for: Callable[[str], float]) -> list[str]:
        stale = [k for k, seen in self._last_seen.items() if seen < now_ts - ttl_for(k)]
        for key in stale:
            self._points.pop(key, None)
            self._last_seen.pop(key, None)
        return stale
