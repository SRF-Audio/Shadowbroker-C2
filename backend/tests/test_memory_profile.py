import asyncio
from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from services import memory_profile

_HOLDER: dict[int, dict] = {}


class _Client:
    def __init__(self, peer_ip: str, headers=None):
        from main import app

        self._loop = asyncio.new_event_loop()
        self._transport = ASGITransport(app=app, client=(peer_ip, 12345))
        self._base = f"http://{peer_ip}:8000"
        self._headers = headers or {}

    def request(self, method: str, url: str, **kw):
        async def go():
            async with AsyncClient(
                transport=self._transport, base_url=self._base, headers=self._headers
            ) as ac:
                return await ac.request(method, url, **kw)

        return self._loop.run_until_complete(go())

    def close(self):
        self._loop.close()


@pytest.fixture
def remote():
    client = _Client("1.2.3.4")
    yield client
    client.close()


@pytest.fixture
def operator():
    key = "memory-operator-key-" + "x" * 32
    client = _Client("127.0.0.1", headers={"X-Admin-Key": key})
    with patch("auth._current_admin_key", return_value=key):
        yield client
    client.close()


def test_large_module_container_is_named_with_its_size():
    _HOLDER.clear()
    for i in range(3000):
        _HOLDER[i] = {"id": i, "payload": [float(i)] * 20}
    try:
        rows = memory_profile.module_containers(min_len=1000, top=200)
    finally:
        _HOLDER.clear()
    match = [row for row in rows if row["name"].endswith("test_memory_profile._HOLDER")]
    assert match
    assert match[0]["len"] == 3000
    assert match[0]["est_mb"] > 0.5


def test_estimate_scales_with_container_length():
    small = memory_profile.estimate_size([{"a": [1.0] * 10} for _ in range(300)])
    large = memory_profile.estimate_size([{"a": [1.0] * 10} for _ in range(3000)])
    assert large[0] == 3000
    assert 8 < large[1] / small[1] < 12


def test_process_table_lists_this_process_with_rss():
    import os

    rows = memory_profile.process_table()
    mine = [row for row in rows if row["pid"] == os.getpid()]
    assert mine
    assert mine[0]["rss_mb"] > 0
    assert mine[0]["anon_mb"] > 0


def test_tracemalloc_reports_growth_since_start():
    memory_profile.tracemalloc_start()
    try:
        keep = [bytearray(1024) for _ in range(5000)]
        report = memory_profile.tracemalloc_report(top=10)
        assert report["active"] is True
        assert any(row["growth_mb"] > 1 for row in report["growth"])
        assert keep
    finally:
        memory_profile.tracemalloc_stop()
    assert memory_profile.tracemalloc_report()["active"] is False


def test_report_endpoints_reject_remote_callers(remote):
    assert remote.request("GET", "/api/debug/memory").status_code == 403
    assert remote.request("GET", "/api/debug/memory/tracemalloc").status_code == 403
    response = remote.request("POST", "/api/debug/memory/tracemalloc", json={"action": "start"})
    assert response.status_code == 403
    assert not memory_profile.tracemalloc.is_tracing()


def test_report_endpoint_returns_sections_for_operator(operator):
    response = operator.request("GET", "/api/debug/memory", params={"include_gc": "true", "trim": "true", "top": 5})
    assert response.status_code == 200
    body = response.json()
    assert body["processes"]
    assert {"cgroup", "layers", "containers", "gc_types", "trim"} <= set(body)


def test_tracemalloc_endpoint_round_trip(operator):
    started = operator.request("POST", "/api/debug/memory/tracemalloc", json={"action": "start"})
    assert started.json() == {"ok": True, "active": True}
    try:
        report = operator.request("GET", "/api/debug/memory/tracemalloc", params={"top": 5})
        assert report.json()["active"] is True
    finally:
        stopped = operator.request("POST", "/api/debug/memory/tracemalloc", json={"action": "stop"})
    assert stopped.json() == {"ok": True, "active": False}


class _Holder:
    def __init__(self):
        self.items = {i: [float(i)] * 10 for i in range(2000)}


_INSTANCE = _Holder()


def test_unbounded_state_inside_a_singleton_is_named():
    rows = memory_profile.module_containers(min_len=1000, top=200)
    assert any(row["name"].endswith("test_memory_profile._INSTANCE.items") for row in rows)


def test_estimate_is_not_truncated_for_containers_of_large_items():
    import sys

    items = [[[i + j * 0.5, i - j * 0.25] for j in range(4000)] for i in range(210)]
    row = sys.getsizeof([0.5, 0.25]) + 2 * sys.getsizeof(0.5)
    expected = sys.getsizeof(items) + 210 * (sys.getsizeof(items[0]) + 4000 * row)
    count, estimate = memory_profile.estimate_size(items)
    assert count == 210
    assert 0.95 < estimate / expected < 1.05


_SHORT_BUT_HEAVY = {gen: [{"id": i, "v": [float(i)] * 8} for i in range(1500)] for gen in range(4)}


def test_short_container_with_heavy_values_is_still_reported():
    rows = memory_profile.module_containers(min_len=500, top=500)
    match = [row for row in rows if row["name"].endswith("test_memory_profile._SHORT_BUT_HEAVY")]
    assert match
    assert match[0]["len"] == 4
    assert match[0]["est_mb"] > 1


def test_small_budget_bounds_the_objects_measured(monkeypatch):
    visited_total = []
    real = memory_profile._measure

    def counting(root, limit):
        size, visited = real(root, limit)
        visited_total.append(visited)
        return size, visited

    monkeypatch.setattr(memory_profile, "_measure", counting)
    items = [[[float(j), float(j)] for j in range(100)] for _ in range(500)]
    memory_profile.estimate_size(items, budget=1000)
    assert sum(visited_total) < 1000 + 400
    visited_total.clear()
    memory_profile.estimate_size(items)
    assert sum(visited_total) > 50_000


def test_periodic_summary_does_no_gc_walk_on_the_calling_thread(monkeypatch, caplog):
    import logging
    import threading

    callers = []

    def fake_gc_types(top=25):
        callers.append(threading.current_thread().name)
        return []

    monkeypatch.setattr(memory_profile, "gc_type_counts", fake_gc_types)
    monkeypatch.setattr(memory_profile, "_log_calls", 0)
    with caplog.at_level(logging.INFO, logger=memory_profile.logger.name):
        memory_profile.log_memory_summary()
        for thread in threading.enumerate():
            if thread.name == "memory-profile-gc":
                thread.join(5)
    assert any(record.getMessage().startswith("memory_profile {") for record in caplog.records)
    assert callers == ["memory-profile-gc"]


def test_pymalloc_stats_reports_arena_and_block_bytes():
    stats = memory_profile.pymalloc_stats()
    assert stats["bytes in allocated blocks"] > 0
    assert stats["arenas allocated current"] >= 1
    assert stats["allocated_blocks"] > 0


def test_heap_option_adds_python_heap_to_the_report(operator):
    body = operator.request("GET", "/api/debug/memory", params={"heap": "true", "top": 3}).json()
    assert body["python_heap"]["bytes in allocated blocks"] > 0


_ALIASED = {i: [float(i)] * 40 for i in range(2000)}
_ALIASED_AGAIN = _ALIASED


def test_one_container_imported_under_two_names_is_reported_once():
    rows = memory_profile.module_containers(min_len=1000, top=500)
    names = [row["name"] for row in rows if row["len"] == 2000 and row["est_mb"] > 0.5]
    assert len([n for n in names if "_ALIASED" in n]) == 1
