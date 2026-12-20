import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("readme_status", HERE / "readme_status.py")
rs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rs)
render = rs.load("render")


def row():
    return {
        "priority": 1,
        "issue": 5,
        "issue_state": "open",
        "fork_pr": 10,
        "fork_pr_status": "merged, deployed",
        "fork_pr_state": "merged",
        "upstream_issues": [],
        "upstream_pr": 900,
        "upstream_pr_status": "open, no review yet",
        "upstream_pr_state": "open",
        "fork_blocked_by": [],
        "upstream_blocked_by": [],
    }


REPOS = {"fork": "o/f", "upstream": "u/r"}


class Section(unittest.TestCase):
    def test_splice_keeps_the_rest_and_is_idempotent(self):
        text = f"top\n{rs.START}\nold\n{rs.END}\nrest\n"
        once, _ = rs.update([row()], REPOS, text, render)
        twice, _ = rs.update([row()], REPOS, once, render)
        self.assertEqual(once, twice)
        self.assertTrue(once.startswith("top\n"))
        self.assertTrue(once.endswith(f"{rs.END}\nrest\n"))
        self.assertIn("github.com/o/f/issues/5", once)
        self.assertNotIn("deployed", once)
        self.assertIn("</details>\n\n" + rs.END, once)

    def test_document_matches_what_the_status_page_compares(self):
        _, document = rs.update([row()], REPOS, f"{rs.START}\n{rs.END}\n", render)
        self.assertEqual(document, render.document([row()]))


if __name__ == "__main__":
    unittest.main()
