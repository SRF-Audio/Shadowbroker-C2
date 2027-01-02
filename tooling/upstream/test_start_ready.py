import datetime
import importlib.util
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("start_ready", HERE / "start_ready.py")
start = importlib.util.module_from_spec(spec)
spec.loader.exec_module(start)

FORK = "SRF-Audio/ShadowBroker-C2"


def pr(number, head="fix/a", merged=True, repo=FORK):
    return {
        "number": number,
        "merged": merged,
        "baseRefName": "main",
        "headRefName": head,
        "mergeCommit": {"oid": f"sha{number}"},
        "repository": {"nameWithOwner": repo},
    }


def issue(number, prs, status="Upstream Ready", repo=FORK):
    return {
        "status": {"name": status} if status else None,
        "content": {
            "__typename": "Issue",
            "number": number,
            "repository": {"nameWithOwner": repo},
            "closedByPullRequestsReferences": {"nodes": prs},
        },
    }


def pr_card(number, head="fix/a", status="Upstream Ready", merged=True):
    return {"status": {"name": status}, "content": {"__typename": "PullRequest", **pr(number, head, merged)}}


def lookups(branches=("fix/a-upstream",), upstream=None, runs=None, force=False):
    runs = runs or {}
    return {
        "branch_exists": lambda name: name in branches,
        "upstream_pr": lambda branch: (upstream or {}).get(branch),
        "submission_runs": lambda sha: runs.get(sha, []),
        "force": force,
    }


class Resolve(unittest.TestCase):
    def test_issue_with_one_merged_pr_starts_it(self):
        entries = start.plan([issue(10, [pr(20)])], FORK, None, lookups())
        self.assertEqual([(e["action"], e["fork_pr"], e["branch"]) for e in entries], [("start", 20, "fix/a-upstream")])

    def test_pr_card_is_the_pr_itself(self):
        entries = start.plan([pr_card(20)], FORK, None, lookups())
        self.assertEqual(entries[0]["action"], "start")
        self.assertEqual(entries[0]["fork_pr"], 20)

    def test_issue_and_its_pr_card_start_once(self):
        entries = start.plan([issue(10, [pr(20)]), pr_card(20)], FORK, None, lookups())
        self.assertEqual([e["action"] for e in entries], ["start"])

    def test_cards_not_ready_are_ignored(self):
        nodes = [issue(10, [pr(20)], status="Fork In Progress"), issue(11, [pr(21)], status=None)]
        self.assertEqual(start.plan(nodes, FORK, None, lookups()), [])

    def test_other_repositories_are_ignored(self):
        self.assertEqual(start.plan([issue(10, [pr(20)], repo="BigBodyCobain/Shadowbroker")], FORK, None, lookups()), [])

    def test_no_merged_pr_is_an_error(self):
        entries = start.plan([issue(10, [pr(20, merged=False)])], FORK, None, lookups())
        self.assertEqual(entries[0]["action"], "error")
        self.assertIn("no merged fork PR", entries[0]["reason"])

    def test_several_merged_prs_submit_the_latest_upstream_bound_one(self):
        entries = start.plan([issue(10, [pr(20), pr(21), pr(22, head="tooling/x")])], FORK, None, lookups())
        self.assertEqual([(e["action"], e["fork_pr"]) for e in entries], [("start", 21)])

    def test_pr_from_a_non_upstream_branch_is_an_error(self):
        entries = start.plan([issue(10, [pr(20, head="tooling/x")])], FORK, None, lookups())
        self.assertEqual(entries[0]["action"], "error")
        self.assertIn("not an upstream-bound", entries[0]["reason"])

    def test_missing_clean_branch_is_an_error(self):
        entries = start.plan([issue(10, [pr(20)])], FORK, None, lookups(branches=()))
        self.assertEqual(entries[0]["action"], "error")
        self.assertIn("clean branch", entries[0]["reason"])

    def test_head_already_clean_is_used(self):
        entries = start.plan([issue(10, [pr(20, head="fix/a-upstream")])], FORK, None, lookups(branches=("fix/a-upstream",)))
        self.assertEqual(entries[0]["branch"], "fix/a-upstream")
        entries = start.plan([issue(10, [pr(20, head="fix/a-upstream-2")])], FORK, None, lookups(branches=("fix/a-upstream-2",)))
        self.assertEqual(entries[0]["branch"], "fix/a-upstream-2")


class Repeat(unittest.TestCase):
    def test_existing_upstream_pr_is_skipped(self):
        entries = start.plan([issue(10, [pr(20)])], FORK, None, lookups(upstream={"fix/a-upstream": 900}))
        self.assertEqual(entries[0]["action"], "skip")
        self.assertIn("900", entries[0]["reason"])

    def test_active_run_is_skipped(self):
        runs = {"sha20": [{"id": 5, "status": "waiting", "conclusion": None}]}
        entries = start.plan([issue(10, [pr(20)])], FORK, None, lookups(runs=runs))
        self.assertEqual(entries[0]["action"], "skip")
        self.assertEqual(entries[0]["runs"], [5])

    def test_finished_attempt_is_not_started_again(self):
        runs = {"sha20": [{"id": 5, "status": "completed", "conclusion": "failure"}]}
        entries = start.plan([issue(10, [pr(20)])], FORK, None, lookups(runs=runs))
        self.assertEqual(entries[0]["action"], "skip")
        self.assertIn("failure", entries[0]["reason"])

    def test_explicit_issue_retries_a_finished_attempt(self):
        runs = {"sha20": [{"id": 5, "status": "completed", "conclusion": "failure"}]}
        entries = start.plan([issue(10, [pr(20)])], FORK, 10, lookups(runs=runs, force=True))
        self.assertEqual(entries[0]["action"], "start")

    def test_explicit_issue_still_skips_an_active_run(self):
        runs = {"sha20": [{"id": 5, "status": "waiting", "conclusion": None}]}
        entries = start.plan([issue(10, [pr(20)])], FORK, 10, lookups(runs=runs, force=True))
        self.assertEqual(entries[0]["action"], "skip")

    def test_explicit_issue_ignores_other_cards_and_reports_status(self):
        nodes = [issue(10, [pr(20)], status="Todo"), issue(11, [pr(21)])]
        entries = start.plan(nodes, FORK, 10, lookups())
        self.assertEqual([e["action"] for e in entries], ["error"])
        self.assertIn("Todo", entries[0]["reason"])


class Unmapped(unittest.TestCase):
    def test_recent_unrecorded_run_is_reported(self):
        clock = lambda: datetime.datetime(2026, 12, 29, 12, 0, tzinfo=datetime.timezone.utc)
        runs = [
            {"id": 1, "created_at": "2026-12-29T11:58:00Z"},
            {"id": 2, "created_at": "2026-12-29T11:00:00Z"},
            {"id": 3, "created_at": "2026-12-29T11:59:00Z"},
        ]
        self.assertEqual(start.unmapped_recent_runs(runs, {3}, clock), [1])


if __name__ == "__main__":
    unittest.main()
