import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import autofill


def data():
    return {
        "merged_prs": {
            "10": {"title": "Fix the thing", "head_ref": "fix/thing", "issues": [{"number": 5, "labels": ["bug"]}], "files": ["frontend/a.ts"]},
            "11": {"title": "Notes", "head_ref": "docs/notes", "issues": [], "files": ["docs/a.md", "README.md"]},
            "12": {"title": "No issue", "head_ref": "chore/x", "issues": [], "files": ["tooling/x.py"]},
        },
        "upstream_prs": [
            {"number": 900, "head_ref": "fix/thing-upstream", "merged": False, "state": "open", "merge_commit": None},
        ],
    }


def manifest():
    return {"ignore": {"prs": [], "commits": []}, "changes": []}


class Autofill(unittest.TestCase):
    def test_entry_kind_comes_from_issue_labels(self):
        m = manifest()
        autofill.autofill(m, [10], data(), lambda sha: False)
        self.assertEqual(m["changes"][0]["kind"], "fix")
        self.assertEqual(m["changes"][0]["fork_issues"], [5])
        self.assertEqual(m["changes"][0]["title"], "Fix the thing")

    def test_pr_label_classifies_when_there_is_no_issue(self):
        d = data()
        d["merged_prs"]["12"]["labels"] = ["tooling"]
        m = manifest()
        autofill.autofill(m, [12], d, lambda sha: False)
        self.assertEqual(m["changes"][0]["kind"], "tooling")

    def test_unclassified_entries_are_reclassified_once_labelled(self):
        d = data()
        m = {"ignore": {"prs": [], "commits": []}, "changes": [{"title": "x", "kind": "unclassified", "pr": 12}]}
        autofill.autofill(m, [], d, lambda sha: False)
        self.assertEqual(m["changes"][0]["kind"], "unclassified")
        d["merged_prs"]["12"]["labels"] = ["bug"]
        autofill.autofill(m, [], d, lambda sha: False)
        self.assertEqual(m["changes"][0]["kind"], "fix")

    def test_docs_only_prs_are_ignored_by_path(self):
        m = manifest()
        autofill.autofill(m, [11], data(), lambda sha: False)
        self.assertEqual(m["ignore"]["prs"], [11])
        self.assertEqual(m["changes"], [])

    def test_pr_without_a_labelled_issue_is_unclassified(self):
        m = manifest()
        autofill.autofill(m, [12], data(), lambda sha: False)
        self.assertEqual(m["changes"][0]["kind"], "unclassified")

    def test_open_upstream_pr_is_linked_to_its_fork_change(self):
        m = manifest()
        autofill.autofill(m, [10], data(), lambda sha: False)
        self.assertEqual(m["changes"][0]["upstream_pr"], 900)
        self.assertEqual(m["changes"][0]["upstream_branch"], "fix/thing-upstream")

    def test_squash_merge_commit_is_recorded_only_when_it_is_on_upstream_main(self):
        d = data()
        d["upstream_prs"][0].update(merged=True, state="merged", merge_commit="abc")
        m = manifest()
        autofill.autofill(m, [10], d, lambda sha: True)
        self.assertEqual(m["changes"][0]["merged_upstream"], {"commit": "abc"})
        m = manifest()
        autofill.autofill(m, [10], d, lambda sha: False)
        self.assertNotIn("merged_upstream", m["changes"][0])

    def test_unknown_pr_is_left_for_the_unaccounted_report(self):
        m = manifest()
        self.assertEqual(autofill.autofill(m, [99], data(), lambda sha: False), [])
        self.assertEqual(m["changes"], [])


if __name__ == "__main__":
    unittest.main()
