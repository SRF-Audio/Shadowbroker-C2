RIPE_SEVERITY_BASE = 10
RIPE_SEVERITY_PER_PROBE = 2
RIPE_SEVERITY_CAP = 80

FIRE_INTENSITY_BANDS = ((100.0, "EXTREME"), (20.0, "HIGH"), (5.0, "MODERATE"))


def fire_intensity(frp):
    if not isinstance(frp, (int, float)) or frp <= 0:
        return "UNKNOWN"
    for floor, label in FIRE_INTENSITY_BANDS:
        if frp >= floor:
            return label
    return "LOW"


def ripe_severity(probe_count):
    return min(RIPE_SEVERITY_CAP, RIPE_SEVERITY_BASE + probe_count * RIPE_SEVERITY_PER_PROBE)


def ripe_outage_details(probe_count, severity):
    return {
        "source_label": "RIPE Atlas",
        "measure_label": "DISCONNECTED PROBES",
        "measure_value": str(probe_count),
        "severity_note": (
            f"Score {severity}% is derived, not measured: {RIPE_SEVERITY_BASE} plus "
            f"{RIPE_SEVERITY_PER_PROBE} per disconnected probe, capped at {RIPE_SEVERITY_CAP}. "
            "It marks the centroid of the disconnected probes in a country that IODA does not report."
        ),
    }


def ioda_outage_details(datasource, severity):
    return {
        "source_label": f"IODA ({datasource or 'unknown'})",
        "measure_label": "DROP VS HISTORY",
        "measure_value": f"{severity}%",
        "severity_note": (
            "Measured drop in signal compared with this region's own recent history. "
            "Higher means a larger share of the network went dark."
        ),
    }
