import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("render", HERE / "render.py")
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)


def row(**over):
    base = {
        "priority": 1,
        "issue": 5,
        "issue_state": "open",
        "fork_pr": 10,
        "fork_pr_status": "open, checks passing",
        "upstream_issues": [],
        "upstream_pr": None,
        "upstream_pr_status": "not opened",
        "fork_blocked_by": [],
        "upstream_blocked_by": [],
        "next_owner": "Owner",
        "next": "merge",
    }
    base.update(over)
    return base


class Render(unittest.TestCase):
    def test_document_excludes_volatile_fields(self):
        text = render.document([row()])
        self.assertNotIn("next", text)

    def test_readme_status(self):
        committed = [render.published(row())]
        self.assertEqual(render.readme_status(row(), committed), "current")
        self.assertEqual(render.readme_status(row(upstream_pr=816), committed), "stale")
        self.assertEqual(render.readme_status(row(issue=6), committed), "missing")
        self.assertEqual(render.readme_status(row(), None), "unknown")

    def test_markdown_has_all_columns(self):
        lines = render.markdown([row(upstream_blocked_by=[815])]).splitlines()
        self.assertEqual(lines[0].count("|"), len(render.HEADERS) + 1)
        self.assertIn("#815", lines[2])

    def test_page_escapes_and_counts_owner_work(self):
        page = render.page([row(fork_pr_status="<b>")], None, {"generated_at": "now"})
        self.assertIn("&lt;b&gt;", page)
        self.assertIn("Waiting on the owner: 1", page)


if __name__ == "__main__":
    unittest.main()
