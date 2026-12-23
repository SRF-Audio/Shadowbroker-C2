import importlib.util
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("server", HERE / "server.py")
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class Client:
    sweeps = 0

    def __init__(self):
        self.limits = {"core": {"remaining": 4000, "limit": 5000}}

    def sweep(self):
        self.sweeps += 1


class Fake(server.Service):
    def __init__(self, results):
        super().__init__({}, Client(), None)
        self.results = list(results)

    def compute(self):
        item = self.results.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def snapshot(stamp):
    return [], None, {"generated_at": stamp, "warnings": []}


class Refresh(unittest.TestCase):
    def test_successful_refresh_sweeps_the_client_cache_and_failure_does_not(self):
        service = Fake([snapshot("a"), RuntimeError("boom")])
        service.refresh()
        service.refresh()
        self.assertEqual(service.client.sweeps, 1)

    def test_no_data_before_first_refresh(self):
        self.assertIsNone(Fake([]).current())

    def test_failure_keeps_last_good_snapshot_and_reports_it(self):
        service = Fake([snapshot("t1"), RuntimeError("boom")])
        service.refresh()
        service.refresh()
        _rows, _committed, meta = service.current()
        self.assertEqual(meta["generated_at"], "t1")
        self.assertIn("boom", meta["warnings"][0])
        self.assertIn("t1", meta["warnings"][0])

    def test_recovery_clears_the_error(self):
        service = Fake([snapshot("t1"), RuntimeError("boom"), snapshot("t3")])
        for _ in range(3):
            service.refresh()
        self.assertEqual(service.current()[2]["warnings"], [])

    def test_first_failure_still_has_no_data(self):
        service = Fake([RuntimeError("boom")])
        service.refresh()
        self.assertIsNone(service.current())
        self.assertEqual(service.error["message"], "boom")


class Sync(unittest.TestCase):
    def service(self, mode):
        service = Fake([snapshot("t1")])
        service.config = {"sync": mode}
        service.sync_mode = mode
        service.snapshot = {}
        service.refresh()
        return service

    def run_sync(self, service, result):
        calls = []

        def run(client, snap, rows, config, now, write):
            calls.append(write)
            if isinstance(result, Exception):
                raise result
            return {"add_items": [], "items_in_project": 0, "wanted_items": 0, "left_out": {}, "set_status": [], "clear_status": [], "unsorted": [], "counts": {}, "problems": []}, None

        original = server.project_sync.run
        server.project_sync.run = run
        try:
            service.sync()
        finally:
            server.project_sync.run = original
        return calls

    def test_sync_is_off_unless_configured(self):
        self.assertEqual(self.run_sync(self.service(None), None), [])

    def test_write_mode_writes_and_dry_mode_does_not(self):
        self.assertEqual(self.run_sync(self.service("write"), None), [True])
        self.assertEqual(self.run_sync(self.service("dry"), None), [False])

    def test_the_last_plan_is_kept_for_the_sync_endpoint(self):
        service = self.service("dry")
        self.run_sync(service, None)
        self.assertEqual(service.sync_plan["mode"], "dry")
        self.assertEqual(service.sync_plan["plan"]["wanted_items"], 0)

    def test_sync_runs_at_most_once_per_interval(self):
        service = self.service("write")
        self.run_sync(service, None)
        self.assertEqual(self.run_sync(service, None), [])

    def test_a_failed_sync_shows_as_a_warning_and_clears_on_success(self):
        service = self.service("write")
        self.run_sync(service, RuntimeError("no scope"))
        self.assertIn("no scope", service.current()[2]["warnings"][0])
        service.sync_at = 0.0
        self.run_sync(service, None)
        self.assertEqual(service.current()[2]["warnings"], [])


class Logging(unittest.TestCase):
    def capture(self, action):
        import contextlib
        import io
        import json

        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            action()
        return [json.loads(line) for line in buffer.getvalue().splitlines()]

    def test_failed_refresh_logs_the_error_in_structure(self):
        service = Fake([RuntimeError("boom")])
        records = self.capture(service.refresh)
        self.assertEqual(records[0]["event"], "refresh_failed")
        self.assertEqual(records[0]["level"], "error")
        self.assertEqual(records[0]["error_type"], "RuntimeError")
        self.assertEqual(records[0]["message"], "boom")
        self.assertIn("traceback", records[0])

    def test_successful_refresh_logs_duration_rows_and_budget(self):
        service = Fake([snapshot("t1")])
        records = self.capture(service.refresh)
        self.assertEqual(records[0]["event"], "refresh_ok")
        self.assertEqual(records[0]["rows"], 0)
        self.assertEqual(records[0]["limits"]["core"]["remaining"], 4000)

    def test_client_report_keeps_only_known_short_fields(self):
        report = server.clean_client_report('{"event":"refresh_page_mismatch","missing":["top"],"evil":"x","message":"' + "a" * 1000 + '"}')
        self.assertEqual(report["missing"], ["top"])
        self.assertNotIn("evil", report)
        self.assertEqual(len(report["message"]), 300)
        self.assertIsNone(server.clean_client_report("not json"))
        self.assertIsNone(server.clean_client_report("[1]"))

    def test_client_report_endpoint_logs_a_warning(self):
        import http.client
        import threading
        from http.server import ThreadingHTTPServer

        service = Fake([])
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.handler(service))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        try:
            def post():
                connection = http.client.HTTPConnection("127.0.0.1", httpd.server_port)
                connection.request("POST", "/api/client-log", body='{"event":"refresh_page_mismatch","missing":["top"],"page_version":"abc"}', headers={"Content-Type": "application/json"})
                self.status = connection.getresponse().status

            records = self.capture(post)
        finally:
            httpd.shutdown()
        self.assertEqual(self.status, 204)
        self.assertEqual(records[0]["event"], "client_report")
        self.assertEqual(records[0]["client_event"], "refresh_page_mismatch")
        self.assertEqual(records[0]["missing"], ["top"])
        self.assertEqual(records[0]["page_version"], "abc")
        self.assertIn("server_page_version", records[0])


if __name__ == "__main__":
    unittest.main()
