"""Diagnostics that name the process and the data structure holding backend memory.

Intent: answer "what is growing" from the running container without guessing.
Sampling keeps every call cheap enough to run against a multi-gigabyte heap.
"""

from __future__ import annotations

import ctypes
import gc
import itertools
import logging
import os
import re
import sys
import threading
import tracemalloc
import types
from array import array
from collections import Counter, deque
from collections.abc import Mapping, Sequence, Set
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_BYTES_PER_MB = 1024 * 1024
_SAMPLE = 200
_LEAF_TYPES = (
    type,
    types.ModuleType,
    types.FunctionType,
    types.MethodType,
    types.BuiltinFunctionType,
)
_SAMPLE_OBJECT_BUDGET = 500_000
_MIN_REPORTED_BYTES = _BYTES_PER_MB
_PERIODIC_OBJECT_BUDGET = 20_000
_GC_LOG_EVERY = 6
_APP_ROOT = str(Path(__file__).resolve().parents[1])
_CGROUP_V2 = Path("/sys/fs/cgroup")
_CGROUP_V1 = Path("/sys/fs/cgroup/memory")
_tracemalloc_baseline: tracemalloc.Snapshot | None = None
_tracemalloc_lock = threading.Lock()
_gc_walk_lock = threading.Lock()
_log_calls = 0


def _mb(value: float) -> float:
    return round(value / _BYTES_PER_MB, 1)


def deep_size(root: Any, limit: int = 20_000_000) -> int:
    return _measure(root, limit)[0]


def _measure(root: Any, limit: int) -> tuple[int, int]:
    seen: set[int] = set()
    stack = [root]
    total = 0
    visited = 0
    while stack and visited < limit:
        obj = stack.pop()
        oid = id(obj)
        if oid in seen:
            continue
        seen.add(oid)
        visited += 1
        total += sys.getsizeof(obj)
        if isinstance(obj, Mapping):
            for key, value in list(obj.items()):
                stack.append(key)
                stack.append(value)
        elif isinstance(obj, (list, tuple, set, frozenset, deque)):
            stack.extend(list(obj))
        elif hasattr(obj, "__dict__") and not isinstance(obj, _LEAF_TYPES):
            stack.append(obj.__dict__)
    return total, visited


def _is_container(value: Any) -> bool:
    if isinstance(value, (str, bytes, bytearray, memoryview)):
        return False
    return isinstance(value, (Mapping, Sequence, Set, deque, array))


def _sample(value: Any) -> list[Any]:
    if isinstance(value, Mapping):
        return list(itertools.islice(value.items(), _SAMPLE))
    return list(itertools.islice(value, _SAMPLE))


def estimate_size(value: Any, budget: int = _SAMPLE_OBJECT_BUDGET) -> tuple[int, int]:
    try:
        count = len(value)
    except TypeError:
        return 0, 0
    if isinstance(value, array):
        return count, value.itemsize * count
    shallow = sys.getsizeof(value)
    if count == 0:
        return 0, shallow
    for _ in range(3):
        try:
            sample = _sample(value)
            break
        except RuntimeError:
            continue
    else:
        return count, shallow
    if not sample:
        return count, shallow
    measured = 0
    total = 0
    spent = 0
    for item in sample:
        size, visited = _measure(item, max(budget * 4, 100_000))
        total += size
        spent += visited
        measured += 1
        if spent >= budget:
            break
    return count, int(shallow + (total / measured) * count)


def _first_party_instance(value: Any) -> bool:
    module = sys.modules.get(type(value).__module__)
    path = getattr(module, "__file__", "") or ""
    return path.startswith(_APP_ROOT) and hasattr(value, "__dict__") and not isinstance(value, type)


def _scan_namespace(
    prefix: str,
    namespace: Mapping[str, Any],
    min_len: int,
    rows: list[dict],
    budget: int,
    seen: set[int],
    nested: bool = False,
) -> None:
    for name, value in list(namespace.items()):
        if name.startswith("__"):
            continue
        if id(value) in seen:
            continue
        if _is_container(value):
            seen.add(id(value))
            try:
                count, size = estimate_size(value, budget)
            except Exception:
                continue
            if count >= min_len or size >= _MIN_REPORTED_BYTES:
                rows.append({"name": f"{prefix}.{name}", "type": type(value).__name__, "len": count, "est_mb": _mb(size)})
        elif not nested and _first_party_instance(value):
            seen.add(id(value))
            _scan_namespace(f"{prefix}.{name}", vars(value), min_len, rows, budget, seen, nested=True)


def module_containers(
    min_len: int = 500, top: int = 30, budget: int = _SAMPLE_OBJECT_BUDGET
) -> list[dict]:
    rows: list[dict] = []
    seen: set[int] = set()
    for module_name, module in sorted(sys.modules.items()):
        path = getattr(module, "__file__", "") or ""
        if module is None or not path.startswith(_APP_ROOT):
            continue
        _scan_namespace(module_name, vars(module), min_len, rows, budget, seen)
    rows.sort(key=lambda row: row["est_mb"], reverse=True)
    return rows[:top]


def layer_sizes(budget: int = _SAMPLE_OBJECT_BUDGET) -> list[dict]:
    from services.fetchers._store import _data_lock, latest_data

    with _data_lock:
        items = list(latest_data.items())
    rows = []
    for key, value in items:
        if not _is_container(value):
            continue
        count, size = estimate_size(value, budget)
        rows.append({"layer": key, "len": count, "est_mb": _mb(size)})
    rows.sort(key=lambda row: row["est_mb"], reverse=True)
    return rows


def _status_fields(pid: str) -> dict[str, int]:
    fields: dict[str, int] = {}
    with open(f"/proc/{pid}/status", encoding="utf-8") as handle:
        for line in handle:
            key, _, rest = line.partition(":")
            if key in ("VmRSS", "RssAnon", "RssFile", "Threads"):
                fields[key] = int(rest.split()[0])
    return fields


def process_table() -> list[dict]:
    rows = []
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        try:
            fields = _status_fields(entry)
            with open(f"/proc/{entry}/cmdline", "rb") as handle:
                command = handle.read().replace(b"\0", b" ").decode("utf-8", "replace").strip()
        except OSError:
            continue
        rows.append(
            {
                "pid": int(entry),
                "command": command[:120],
                "rss_mb": _mb(fields.get("VmRSS", 0) * 1024),
                "anon_mb": _mb(fields.get("RssAnon", 0) * 1024),
                "threads": fields.get("Threads", 0),
            }
        )
    rows.sort(key=lambda row: row["rss_mb"], reverse=True)
    return rows


def cgroup_memory() -> dict[str, Any]:
    result: dict[str, Any] = {}
    try:
        result["current_mb"] = _mb(int((_CGROUP_V2 / "memory.current").read_text()))
        limit = (_CGROUP_V2 / "memory.max").read_text().strip()
        result["limit_mb"] = None if limit == "max" else _mb(int(limit))
        stat = dict(line.split() for line in (_CGROUP_V2 / "memory.stat").read_text().splitlines())
        for key in ("anon", "file", "kernel", "slab", "shmem"):
            if key in stat:
                result[f"{key}_mb"] = _mb(int(stat[key]))
        return result
    except (OSError, ValueError):
        pass
    try:
        result["current_mb"] = _mb(int((_CGROUP_V1 / "memory.usage_in_bytes").read_text()))
        result["limit_mb"] = _mb(int((_CGROUP_V1 / "memory.limit_in_bytes").read_text()))
        stat = dict(line.split() for line in (_CGROUP_V1 / "memory.stat").read_text().splitlines())
        result["anon_mb"] = _mb(int(stat.get("rss", 0)))
        result["file_mb"] = _mb(int(stat.get("cache", 0)))
    except (OSError, ValueError):
        pass
    return result


def gc_type_counts(top: int = 25) -> list[dict]:
    counts: Counter[str] = Counter()
    sizes: Counter[str] = Counter()
    for obj in gc.get_objects():
        name = type(obj).__name__
        counts[name] += 1
        sizes[name] += sys.getsizeof(obj)
    return [
        {"type": name, "count": counts[name], "shallow_mb": _mb(sizes[name])}
        for name, _ in sizes.most_common(top)
    ]


_PYMALLOC_KEYS = (
    "arenas allocated current",
    "bytes in allocated blocks",
    "bytes in available blocks",
    "unused pools",
    "bytes lost to pool headers",
    "bytes lost to quantization",
    "bytes lost to arena alignment",
)


def pymalloc_stats() -> dict[str, float]:
    read_fd, write_fd = os.pipe()
    saved = os.dup(2)
    try:
        os.dup2(write_fd, 2)
        try:
            sys._debugmallocstats()
        finally:
            os.dup2(saved, 2)
    finally:
        os.close(saved)
        os.close(write_fd)
    with os.fdopen(read_fd, "r", errors="replace") as handle:
        text = handle.read()
    stats: dict[str, float] = {}
    for line in text.splitlines():
        match = re.match(r"^\s*(?:# )?(.*?)\s*=\s*([\d,]+)\s*$", line)
        if not match:
            continue
        label = re.sub(r"^\d+\s+", "", match.group(1))
        value = int(match.group(2).replace(",", ""))
        for key in _PYMALLOC_KEYS:
            if key in label:
                stats[key] = _mb(value) if key != "arenas allocated current" else value
    stats["allocated_blocks"] = sys.getallocatedblocks()
    return stats


def trim_heap() -> dict[str, float]:
    before = _status_fields(str(os.getpid())).get("VmRSS", 0)
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except OSError:
        return {"rss_before_mb": _mb(before * 1024), "rss_after_mb": _mb(before * 1024)}
    after = _status_fields(str(os.getpid())).get("VmRSS", 0)
    return {"rss_before_mb": _mb(before * 1024), "rss_after_mb": _mb(after * 1024)}


def memory_report(
    *, include_gc: bool = False, trim: bool = False, heap: bool = False, top: int = 30
) -> dict[str, Any]:
    report: dict[str, Any] = {
        "cgroup": cgroup_memory(),
        "processes": process_table(),
        "layers": layer_sizes()[:top],
        "containers": module_containers(top=top),
        "tracemalloc_active": tracemalloc.is_tracing(),
    }
    if include_gc:
        report["gc_types"] = gc_type_counts(top)
    if heap:
        report["python_heap"] = pymalloc_stats()
    if trim:
        report["trim"] = trim_heap()
    return report


def tracemalloc_start(frames: int = 1) -> None:
    global _tracemalloc_baseline
    with _tracemalloc_lock:
        if not tracemalloc.is_tracing():
            tracemalloc.start(max(1, min(frames, 8)))
        _tracemalloc_baseline = tracemalloc.take_snapshot()


def tracemalloc_stop() -> None:
    global _tracemalloc_baseline
    with _tracemalloc_lock:
        if tracemalloc.is_tracing():
            tracemalloc.stop()
        _tracemalloc_baseline = None


def tracemalloc_report(top: int = 30) -> dict[str, Any]:
    with _tracemalloc_lock:
        if not tracemalloc.is_tracing() or _tracemalloc_baseline is None:
            return {"active": False, "growth": [], "largest": []}
        snapshot = tracemalloc.take_snapshot()
        baseline = _tracemalloc_baseline
    snapshot = snapshot.filter_traces((tracemalloc.Filter(False, tracemalloc.__file__),))
    growth = [
        {
            "where": str(stat.traceback),
            "growth_mb": _mb(stat.size_diff),
            "size_mb": _mb(stat.size),
            "count_diff": stat.count_diff,
        }
        for stat in snapshot.compare_to(baseline, "lineno")[:top]
    ]
    largest = [
        {"where": str(stat.traceback), "size_mb": _mb(stat.size), "count": stat.count}
        for stat in snapshot.statistics("lineno")[:top]
    ]
    traced, peak = tracemalloc.get_traced_memory()
    return {"active": True, "traced_mb": _mb(traced), "peak_mb": _mb(peak), "growth": growth, "largest": largest}


def _log_gc_walk() -> None:
    if not _gc_walk_lock.acquire(blocking=False):
        return
    try:
        logger.info("memory_profile_gc types=%s", gc_type_counts(12))
    finally:
        _gc_walk_lock.release()


def log_memory_summary() -> None:
    global _log_calls
    _log_calls += 1
    summary = {
        "cgroup": cgroup_memory(),
        "processes": [
            {"pid": row["pid"], "command": row["command"][:40], "rss_mb": row["rss_mb"]}
            for row in process_table()[:4]
        ],
        "layers": layer_sizes(_PERIODIC_OBJECT_BUDGET)[:8],
        "containers": module_containers(top=8, budget=_PERIODIC_OBJECT_BUDGET),
        "gc_counts": gc.get_count(),
        "allocated_blocks": sys.getallocatedblocks(),
        "threads": threading.active_count(),
    }
    logger.info("memory_profile %s", summary)
    if _log_calls % _GC_LOG_EVERY == 1:
        threading.Thread(target=_log_gc_walk, daemon=True, name="memory-profile-gc").start()
