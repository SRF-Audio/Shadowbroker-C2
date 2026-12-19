#!/usr/bin/env python3
"""Add explicit celeb/royal tails to tracked_names.json.

Does NOT import plane-alert joke tags into tracked_names.json.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SB_PATH = ROOT / "backend" / "data" / "tracked_names.json"

MANUAL_TRACKED: list[tuple[str, str, list[str]]] = [
    ("Michael Dell", "Celebrity", ["N28ZD"]),
    ("Lady Moura", "Celebrity", ["VP-CNR"]),
    ("Lewis Hamilton", "Celebrity", ["G-OFOM"]),
    ("Mario Andretti", "Celebrity", ["N500MA"]),
    ("Frank Lowry", "Celebrity", ["N613LF"]),
    ("Mukesh Ambani", "Celebrity", ["VT-AKV"]),
    ("Judge Judy", "Celebrity", ["N555QB"]),
    ("Monaco Royal Family", "Royal", ["3A-MGA"]),
    ("PGA Tour", "Sports", ["N795HG"]),
]


def norm_reg(s: str) -> str:
    return (s or "").strip().upper()


def load_git_baseline() -> set[str]:
    raw = subprocess.check_output(
        ["git", "-C", str(ROOT), "show", "HEAD:backend/data/tracked_names.json"],
    )
    data = json.loads(raw)
    return set(data.get("details", {}).keys())


def steal_reg(details: dict, reg: str, protect_names: set[str]) -> None:
    reg = norm_reg(reg)
    for name, info in list(details.items()):
        if name in protect_names:
            continue
        regs = info.get("registrations", [])
        kept = [r for r in regs if norm_reg(r) != reg]
        if len(kept) != len(regs):
            if kept:
                info["registrations"] = kept
            else:
                del details[name]


def ensure_entry(
    details: dict,
    names_list: list,
    name: str,
    category: str,
    reg: str,
    *,
    protect_names: set[str] | None = None,
) -> bool:
    reg = norm_reg(reg)
    if not reg:
        return False
    steal_reg(details, reg, protect_names or set())
    entry = details.setdefault(name, {"category": category, "registrations": []})
    entry["category"] = category
    if reg not in {norm_reg(r) for r in entry["registrations"]}:
        entry["registrations"].append(reg)
    if name not in {n["name"] for n in names_list}:
        names_list.append({"name": name, "category": category})
    return True


def main() -> None:
    baseline_keys = load_git_baseline()

    with SB_PATH.open(encoding="utf-8") as f:
        sb = json.load(f)

    details: dict = sb.setdefault("details", {})
    names_list: list[dict] = sb.setdefault("names", [])

    manual_added = 0
    for name, category, regs in MANUAL_TRACKED:
        for reg in regs:
            if ensure_entry(details, names_list, name, category, reg, protect_names=baseline_keys):
                manual_added += 1

    for key in baseline_keys:
        if key not in details:
            raise RuntimeError(f"Baseline tracked name lost: {key}")

    names_list.sort(key=lambda x: x["name"].lower())
    with SB_PATH.open("w", encoding="utf-8") as f:
        json.dump(sb, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print(f"Manual celeb regs added: {manual_added}")
    print(f"tracked_names details: {len(details)}")
    print(f"tracked_names registrations: {sum(len(v.get('registrations',[])) for v in details.values())}")


if __name__ == "__main__":
    main()
