from __future__ import annotations

import math
from collections.abc import Sequence

ON_ROUTE = "on_route"
OFF_ROUTE = "off_route"
UNKNOWN = "unknown"

_EARTH_RADIUS_NM = 3440.065
_MIN_TOLERANCE_NM = 50.0
_TOLERANCE_FRACTION = 0.2

Vector = tuple[float, float, float]


def _unit(lat: float, lon: float) -> Vector:
    phi = math.radians(lat)
    lam = math.radians(lon)
    return (math.cos(phi) * math.cos(lam), math.cos(phi) * math.sin(lam), math.sin(phi))


def _cross(a: Vector, b: Vector) -> Vector:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a: Vector, b: Vector) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _norm(a: Vector) -> float:
    return math.sqrt(_dot(a, a))


def _angle(a: Vector, b: Vector) -> float:
    return math.atan2(_norm(_cross(a, b)), _dot(a, b))


def distance_to_leg_nm(start: tuple[float, float], end: tuple[float, float], lat: float, lon: float) -> float:
    a = _unit(*start)
    b = _unit(*end)
    p = _unit(lat, lon)
    normal = _cross(a, b)
    length = _norm(normal)
    nearest_end = min(_angle(p, a), _angle(p, b))
    if length < 1e-12:
        return nearest_end * _EARTH_RADIUS_NM
    unit_normal = (normal[0] / length, normal[1] / length, normal[2] / length)
    off_plane = _dot(p, unit_normal)
    foot = (
        p[0] - off_plane * unit_normal[0],
        p[1] - off_plane * unit_normal[1],
        p[2] - off_plane * unit_normal[2],
    )
    between = _dot(_cross(a, foot), unit_normal) >= 0 and _dot(_cross(foot, b), unit_normal) >= 0
    if between:
        return math.asin(max(-1.0, min(1.0, abs(off_plane)))) * _EARTH_RADIUS_NM
    return nearest_end * _EARTH_RADIUS_NM


def leg_length_nm(start: tuple[float, float], end: tuple[float, float]) -> float:
    return _angle(_unit(*start), _unit(*end)) * _EARTH_RADIUS_NM


def classify_route(points: Sequence[tuple[float, float]], lat: float, lon: float) -> str:
    if len(points) < 2:
        return UNKNOWN
    for start, end in zip(points, points[1:]):
        tolerance = max(_MIN_TOLERANCE_NM, _TOLERANCE_FRACTION * leg_length_nm(start, end))
        if distance_to_leg_nm(start, end, lat, lon) <= tolerance:
            return ON_ROUTE
    return OFF_ROUTE
