import importlib.util
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("snapshot", HERE / "snapshot.py")
snapshot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snapshot)

CONFIG = {"fork": "o/f", "fork_name": "f", "upstream": "u/r", "owner": "o", "project": 7}
CLOCK = lambda: datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc)


def issue(state="open"):
    return {"state": state, "title": "t", "priority": None, "blocked_by": [], "in_project": False, "created_at": "c", "closed_at": None}


def fork_pr(issues=(), merged=True):
    return {"state": "closed", "draft": False, "merged": merged, "merge_sha": "s", "head_ref": "fix/a", "head_sha": "h", "issues": list(issues), "required_checks_passed": True, "title": "t", "merged_at": "2026-12-20T00:00:00Z"}


class Meta(unittest.TestCase):
    class Client:
        def __init__(self, missing=(), broken=()):
            self.missing, self.broken, self.calls = missing, broken, []

        def get(self, path, keep=None):
            self.calls.append(path)
            if any(path.endswith(name) for name in self.missing):
                raise Meta.other_collect.HttpError(404, path)
            if any(path.endswith(name) for name in self.broken):
                raise RuntimeError("500 " + path)
            if "/compare/" in path:
                return {"behind_by": 0}
            return {"commit": {"sha": "tip"}}

    def setUp(self):
        other = importlib.util.spec_from_file_location("collect", HERE / "collect.py")
        Meta.other_collect = importlib.util.module_from_spec(other)
        other.loader.exec_module(Meta.other_collect)
        self.saved = (snapshot.collect.images_touched, snapshot.collect.load_classify, snapshot.collect.pr_files, snapshot.collect.load_fork_only)
        self.files = {5: ["frontend/a.tsx"], 6: [".github/workflows/x.yml"]}
        snapshot.collect.images_touched = lambda client, repo, number, classify: ["frontend"]
        snapshot.collect.load_classify = lambda: None
        snapshot.collect.pr_files = lambda client, repo, number: self.files[number]
        snapshot.collect.load_fork_only = lambda: (lambda files: bool(files) and all(name.startswith(".github/") for name in files))

    def tearDown(self):
        snapshot.collect.images_touched, snapshot.collect.load_classify, snapshot.collect.pr_files, snapshot.collect.load_fork_only = self.saved

    def test_a_missing_branch_is_recognised_when_the_client_comes_from_another_copy_of_the_module(self):
        self.assertIsNot(self.other_collect.HttpError, snapshot.collect.HttpError)
        client = self.Client(missing=("branches/fix/a-upstream",))
        self.assertEqual(snapshot.upstream_branch(client, "o/f", "fix/a"), "fix/a")

    def test_a_deleted_head_branch_gives_the_merged_head_and_not_clean(self):
        client = self.Client(missing=("branches/fix/a", "branches/fix/a-upstream"))
        meta = snapshot.pr_meta(client, CONFIG, 5, {"head_ref": "fix/a", "head_sha": "merged-head"}, {})
        self.assertEqual(meta, {"images_touched": ["frontend"], "upstream_head_sha": "merged-head", "upstream_clean": None, "only_fork_paths": False})

    def test_fork_only_paths_hold_only_when_every_pr_of_the_issue_is_fork_only(self):
        client = self.Client(missing=("branches/fix/b",))
        pr = {"head_ref": "fix/b", "head_sha": "x"}
        self.assertFalse(snapshot.pr_meta(client, CONFIG, 5, pr, {})["only_fork_paths"])
        self.assertTrue(snapshot.pr_meta(client, CONFIG, 6, pr, {})["only_fork_paths"])
        self.assertFalse(snapshot.pr_meta(client, CONFIG, 6, pr, {}, [5])["only_fork_paths"])

    def test_an_existing_clean_branch_is_still_compared(self):
        client = self.Client(missing=("branches/fix/b",))
        meta = snapshot.pr_meta(client, CONFIG, 5, {"head_ref": "fix/b", "head_sha": "x"}, {})
        self.assertEqual((meta["upstream_head_sha"], meta["upstream_clean"]), ("tip", True))

    def test_a_real_failure_is_never_taken_for_a_missing_branch(self):
        with self.assertRaises(RuntimeError):
            snapshot.pr_meta(self.Client(broken=("branches/fix/a-upstream",)), CONFIG, 5, {"head_ref": "fix/a", "head_sha": "x"}, {})
        with self.assertRaises(RuntimeError):
            snapshot.pr_meta(self.Client(broken=("branches/fix/c-upstream",)), CONFIG, 5, {"head_ref": "fix/c-upstream", "head_sha": "x"}, {})


class Build(unittest.TestCase):
    def setUp(self):
        collect = snapshot.collect
        self.saved = {name: getattr(collect, name) for name in ("repo_issues", "project_issues", "add_blockers", "fork_prs", "upstream_prs", "github_totals", "images_touched", "upstream_open_issues", "pr_files", "load_fork_only", "load_classify", "tree_blobs", "submission_runs")}
        collect.repo_issues = lambda client, repo: {1: issue(), 2: issue("closed")}
        collect.project_issues = lambda client, login, number: {1: {"state": "open", "priority": 3, "blocked_by": []}}
        collect.add_blockers = lambda client, repo, issues: None
        collect.fork_prs = lambda client, owner, name: {10: fork_pr((1,)), 11: fork_pr()}
        collect.upstream_prs = lambda client, upstream, owner: {}
        collect.github_totals = lambda client, fork, upstream, owner: {"fork_issues": 2}
        collect.upstream_open_issues = lambda client, upstream, owner: {900: {"node_id": "I_900", "title": "u"}}
        collect.pr_files = lambda client, repo, number: ["frontend/a.tsx"]
        collect.load_classify = lambda: (lambda files: {"frontend": True})
        collect.load_fork_only = lambda: (lambda files: False)
        collect.tree_blobs = lambda client, repo, ref: {"frontend/a.tsx": "same"}
        collect.submission_runs = lambda client, fork, forks, heads: {"by_pr": {}, "unmapped": []}
        self.light = snapshot.light_meta
        self.meta = snapshot.pr_meta
        snapshot.pr_meta = lambda client, config, number, pr, upstream, *rest: {"images_touched": [], "upstream_head_sha": "h", "upstream_clean": True}
        snapshot.label_events = lambda client, repo, number: []

    def tearDown(self):
        for name, value in self.saved.items():
            setattr(snapshot.collect, name, value)
        snapshot.pr_meta = self.meta

    def test_every_repo_issue_is_kept_and_project_fields_are_merged_in(self):
        data = snapshot.build(None, lambda: None, CONFIG, CLOCK)
        self.assertEqual(sorted(data["issues"]), [1, 2])
        self.assertEqual((data["issues"][1]["priority"], data["issues"][1]["in_project"]), (3, True))
        self.assertFalse(data["issues"][2]["in_project"])

    def test_submission_runs_are_kept_and_an_unreadable_source_leaves_them_unknown(self):
        data = snapshot.build(None, lambda: None, CONFIG, CLOCK)
        self.assertEqual(data["submission_runs"], {"by_pr": {}, "unmapped": []})

        def broken(client, fork, forks, heads):
            raise RuntimeError("403")

        snapshot.collect.submission_runs = broken
        data = snapshot.build(None, lambda: None, CONFIG, CLOCK)
        self.assertIsNone(data["submission_runs"])
        self.assertFalse(data["sources"]["upstream submission runs"]["ok"])

    def test_merged_pr_without_an_issue_gets_light_meta(self):
        data = snapshot.build(None, lambda: None, CONFIG, CLOCK)
        self.assertEqual(data["pr_meta"][11]["images_touched"], ["frontend"])
        self.assertFalse(data["pr_meta"][11]["upstream_clean"])
        self.assertFalse(data["pr_meta"][11]["only_fork_paths"])
        self.assertTrue(data["pr_meta"][11]["in_upstream"])

    def test_a_file_that_differs_from_upstream_main_is_not_in_upstream(self):
        snapshot.collect.tree_blobs = lambda client, repo, ref: {"frontend/a.tsx": repo}
        data = snapshot.build(None, lambda: None, CONFIG, CLOCK)
        self.assertFalse(data["pr_meta"][11]["in_upstream"])

    def test_every_source_records_when_it_was_read(self):
        data = snapshot.build(None, lambda: None, CONFIG, CLOCK)
        self.assertTrue(data["sources"]["fork pull requests"]["ok"])
        self.assertEqual(data["sources"]["fork pull requests"]["read_at"], "2026-12-23T10:00:00+00:00")
        self.assertIsNone(data["sources"]["cluster"]["ok"])

    def test_a_failing_source_is_named_in_the_error(self):
        def broken(client, upstream, owner):
            raise RuntimeError("502 upstream")

        snapshot.collect.upstream_prs = broken
        with self.assertRaises(RuntimeError) as caught:
            snapshot.build(None, lambda: None, CONFIG, CLOCK)
        self.assertIn("upstream pull requests: 502 upstream", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
