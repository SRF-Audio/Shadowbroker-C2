import importlib.util
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("export_module", HERE / "export.py")
export_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export_module)


class Export(unittest.TestCase):
    def test_export_builds_rows_without_cluster_facts(self):
        seen = {}

        def build(client, kube, config):
            seen["deploy"] = kube()
            return {"issues": {1: {"state": "open", "priority": 1, "blocked_by": []}}, "fork_prs": {}, "upstream_prs": {}, "pr_meta": {}, "label_events": {}, "deploy": None, "heartbeat_at": None, "sources": {}, "totals": {}}

        export_module.snap.build = build
        export_module.snap.collect.ancestry = lambda client, repo: (lambda a, d: False)
        data = export_module.export(None, {"fork": "o/f", "upstream": "u/r", "owner": "o"}, datetime(2026, 12, 16, tzinfo=timezone.utc))
        self.assertIsNone(seen["deploy"])
        self.assertEqual(data["rows"][0]["issue"], 1)
        self.assertIn("cluster", data["meta"])


if __name__ == "__main__":
    unittest.main()
