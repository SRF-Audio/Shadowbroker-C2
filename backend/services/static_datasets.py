"""Loader for pinned, versioned open datasets bundled with the backend.

Each dataset is a JSON file under data/datasets and an entry in manifest.json
that records its source, pinned upstream version, license, attribution and the
sha256 of the bundled file. A file whose hash differs from the manifest is never
served: the loader raises instead of falling back.
"""

from __future__ import annotations

import hashlib
import json
import threading
from pathlib import Path
from typing import Any

DATASETS_DIR = Path(__file__).resolve().parent.parent / "data" / "datasets"
MANIFEST_PATH = DATASETS_DIR / "manifest.json"

_lock = threading.Lock()
_cache: dict[str, Any] = {}


class DatasetError(RuntimeError):
    pass


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_manifest(manifest_path: Path = MANIFEST_PATH) -> dict[str, dict[str, Any]]:
    try:
        entries = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise DatasetError(f"dataset manifest unreadable: {exc}") from exc
    return {entry["id"]: entry for entry in entries}


def describe(dataset_id: str, datasets_dir: Path = DATASETS_DIR) -> dict[str, Any]:
    manifest = read_manifest(datasets_dir / "manifest.json")
    if dataset_id not in manifest:
        raise DatasetError(f"unknown dataset: {dataset_id}")
    return manifest[dataset_id]


def load(dataset_id: str, datasets_dir: Path = DATASETS_DIR) -> Any:
    key = f"{datasets_dir}:{dataset_id}"
    with _lock:
        if key in _cache:
            return _cache[key]
        entry = describe(dataset_id, datasets_dir)
        path = datasets_dir / entry["file"]
        if not path.is_file():
            raise DatasetError(f"dataset file missing: {entry['file']}")
        actual = sha256_of(path)
        if actual != entry["sha256"]:
            raise DatasetError(
                f"dataset {dataset_id} failed integrity check: "
                f"expected {entry['sha256']}, found {actual}"
            )
        records = json.loads(path.read_text(encoding="utf-8"))
        if len(records) != entry["records"]:
            raise DatasetError(
                f"dataset {dataset_id} holds {len(records)} records, manifest says {entry['records']}"
            )
        _cache[key] = records
        return records


def clear_cache() -> None:
    with _lock:
        _cache.clear()
