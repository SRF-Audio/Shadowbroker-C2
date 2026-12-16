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
    limits = {"core": {"remaining": 4000, "limit": 5000}}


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
    def test_no_data_before_first_refresh(self):
        self.assertIsNone(Fake([]).current())

    def test_failure_keeps_last_good_snapshot_and_reports_it(self):
        service = Fake([snapshot("t1"), RuntimeError("boom")])
        service.refresh()
        service.refresh()
        rows, committed, meta = service.current()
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


if __name__ == "__main__":
    unittest.main()
