from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class FieldSpec:
    name: str
    type: str
    label: str
    filterable: bool = False
    sortable: bool = False
    aggregatable: bool = False
    path: str = ""

    @property
    def record_path(self) -> str:
        return self.path or self.name

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "type": self.type,
            "label": self.label,
            "filterable": self.filterable,
            "sortable": self.sortable,
            "aggregatable": self.aggregatable,
            "path": self.record_path,
        }


def _text(name: str, label: str, *, aggregatable: bool = False, path: str = "") -> FieldSpec:
    return FieldSpec(name, "string", label, True, True, aggregatable, path)


def _number(name: str, label: str, *, path: str = "") -> FieldSpec:
    return FieldSpec(name, "number", label, True, True, True, path)


def _integer(name: str, label: str, *, aggregatable: bool = False) -> FieldSpec:
    return FieldSpec(name, "integer", label, True, True, aggregatable)


AIRCRAFT_FIELDS: tuple[FieldSpec, ...] = (
    _text("icao24", "ICAO24 address"),
    _text("registration", "Registration"),
    _text("model", "ICAO type", aggregatable=True),
    _text("callsign", "Callsign"),
    _text("aircraft_category", "Aircraft category", aggregatable=True),
    _text("type", "Layer class", aggregatable=True),
    _text("squawk", "Squawk", aggregatable=True),
    _number("alt", "Altitude (m)"),
    _number("speed_knots", "Ground speed (kt)"),
    _number("heading", "Heading (deg)"),
    _text("source", "Data source", aggregatable=True),
    _text("country", "Country of registry", aggregatable=True),
    _text("airline_code", "Airline code", aggregatable=True),
    _text("alert_category", "Alert category", aggregatable=True),
    _text("alert_operator", "Alert operator", aggregatable=True),
    _text("origin_name", "Origin"),
    _text("dest_name", "Destination"),
    _number("fuel_gph", "Fuel burn (gal/h)", path="emissions.fuel_gph"),
    _number("co2_kg_per_hour", "CO2 rate (kg/h)", path="emissions.co2_kg_per_hour"),
    _number("observed_seconds", "Time observed (s)", path="emissions.observed_seconds"),
    _number("fuel_gallons_burned", "Fuel burned (gal)", path="emissions.fuel_gallons_burned"),
    _number("co2_kg_emitted", "CO2 emitted (kg)", path="emissions.co2_kg_emitted"),
)

VESSEL_FIELDS: tuple[FieldSpec, ...] = (
    _integer("mmsi", "MMSI"),
    _integer("imo", "IMO number"),
    _text("name", "Name"),
    _text("callsign", "Callsign"),
    _text("type", "Vessel class", aggregatable=True),
    _integer("ais_type_code", "AIS ship type code", aggregatable=True),
    _number("sog", "Speed over ground (kt)"),
    _number("cog", "Course over ground (deg)"),
    _number("heading", "Heading (deg)"),
    _text("destination", "Destination"),
    _text("country", "Flag country", aggregatable=True),
)

FIELD_SCHEMA: dict[str, tuple[FieldSpec, ...]] = {
    "aircraft": AIRCRAFT_FIELDS,
    "vessels": VESSEL_FIELDS,
}


def field_schema() -> dict[str, list[dict[str, Any]]]:
    return {layer: [spec.as_dict() for spec in specs] for layer, specs in FIELD_SCHEMA.items()}


def has_path(record: dict[str, Any], path: str) -> bool:
    node: Any = record
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return False
        node = node[part]
    return True
