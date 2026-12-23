import importlib.util
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("project_sync", HERE / "project_sync.py")
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)

NOW = datetime(2026, 12, 23, 11, 0, tzinfo=timezone.utc)
CONFIG = {"fork": "O/Fork", "upstream": "U/Repo", "owner": "o", "project": 7}


def snapshot(**over):
    base = {
        "issues": {1: {"node_id": "I_1"}, 2: {"node_id": "I_2"}},
        "fork_prs": {
            10: {"node_id": "P_10", "issues": [], "merged": True, "state": "closed", "head_ref": "fix/a", "author_type": "User"},
            11: {"node_id": "P_11", "issues": [1], "merged": True, "state": "closed", "head_ref": "fix/b", "author_type": "User"},
            12: {"node_id": "P_12", "issues": [], "merged": False, "state": "open", "head_ref": "fix/c", "author_type": "User"},
            13: {"node_id": "P_13", "issues": [], "merged": False, "state": "closed", "head_ref": "fix/d", "author_type": "User"},
            14: {"node_id": "P_14", "issues": [], "merged": True, "state": "closed", "head_ref": "dependabot/x", "author_type": "Bot"},
            15: {"node_id": "P_15", "issues": [], "merged": True, "state": "closed", "head_ref": "docs/register-generated", "author_type": "User"},
            16: {"node_id": "P_16", "issues": [], "merged": True, "state": "closed", "head_ref": "bot/register-upstream-pr-5", "author_type": "User"},
            17: {"node_id": "P_17", "issues": [], "merged": True, "state": "closed", "head_ref": "tooling/x", "author_type": "User"},
            18: {"node_id": "P_18", "issues": [], "merged": True, "state": "closed", "head_ref": "tooling/y", "author_type": "User"},
        },
        "pr_meta": {17: {"only_fork_paths": True}, 18: {"only_fork_paths": False}},
        "upstream_prs": {813: {"node_id": "UP_813"}, 814: {"node_id": "UP_814"}},
        "upstream_open_issues": {900: {"node_id": "UI_900", "title": "x"}},
    }
    base.update(over)
    return base


def project(items=()):
    return {"id": "PRJ", "items": {i["id"]: i for i in items}}


def item(item_id, repo, kind, number):
    return {"id": item_id, "repo": repo, "kind": kind, "number": number}


class Plan(unittest.TestCase):
    def test_every_wanted_item_missing_from_the_project_is_added(self):
        change = sync.plan(snapshot(), project(), CONFIG, NOW)
        self.assertEqual(
            [entry["key"] for entry in change["add_items"]],
            ["o/fork#issue1", "o/fork#issue2", "o/fork#pr10", "o/fork#pr12", "o/fork#pr18", "u/repo#issue900", "u/repo#pr813", "u/repo#pr814"],
        )

    def test_a_pr_that_closes_an_issue_and_an_abandoned_pr_are_not_added(self):
        keys = [entry["key"] for entry in sync.plan(snapshot(), project(), CONFIG, NOW)["add_items"]]
        self.assertNotIn("o/fork#pr11", keys)
        self.assertNotIn("o/fork#pr13", keys)
        for left in (14, 15, 16, 17):
            self.assertNotIn(f"o/fork#pr{left}", keys)

    def test_planning_again_after_the_items_exist_adds_nothing(self):
        items = [item("a", "O/Fork", "issue", 1), item("b", "O/Fork", "issue", 2), item("c", "O/Fork", "pr", 10), item("g", "O/Fork", "pr", 12), item("h", "O/Fork", "pr", 18), item("d", "U/Repo", "issue", 900), item("e", "U/Repo", "pr", 813), item("f", "U/Repo", "pr", 814)]
        change = sync.plan(snapshot(), project(items), CONFIG, NOW)
        self.assertEqual(change["add_items"], [])
        self.assertEqual((change["items_in_project"], change["wanted_items"]), (8, 8))
        self.assertEqual(change["left_out"], {"bot": 1, "register": 2, "fork paths": 1})

    def test_items_added_by_hand_that_are_not_wanted_are_never_a_problem(self):
        items = [item("z", "O/Fork", "issue", 99)]
        change = sync.plan(snapshot(), project(items), CONFIG, NOW)
        self.assertEqual(len(change["add_items"]), 8)


class Client:
    def __init__(self, fail_on=None):
        self.calls = []
        self.fail_on = fail_on

    def graphql(self, query, **variables):
        self.calls.append((query, variables))
        if self.fail_on and self.fail_on in query:
            raise RuntimeError("boom")
        data = {}
        for name in [part.split(":")[0] for part in query.split("{", 1)[1].split(" ") if part.startswith("m") and ":" in part]:
            payload = variables[f"i{int(name[1:])}"]
            data[name] = {"item": {"id": "item-" + payload["contentId"]}} if "contentId" in payload else {}
        return data


def nosleep(_):
    return None


class Apply(unittest.TestCase):
    def run_with(self, client, proj, write):
        original = sync.read_project
        sync.read_project = lambda c, login, number: proj
        try:
            return sync.run(client, snapshot(), CONFIG, NOW, write, sleep=nosleep)
        finally:
            sync.read_project = original

    def test_batches_hold_at_most_twenty_mutations(self):
        client = Client()
        sync.mutate(client, "addProjectV2ItemById", "AddProjectV2ItemByIdInput", "item{id}", [{"projectId": "p", "contentId": str(n)} for n in range(45)], sleep=nosleep)
        self.assertEqual([len(variables) for _, variables in client.calls], [20, 20, 5])

    def test_write_adds_items_then_announces_the_sync_on_the_project(self):
        client = Client()
        change, done = self.run_with(client, project(), True)
        self.assertEqual(done, {"added": 8})
        self.assertIn("addProjectV2ItemById", client.calls[0][0])
        last = client.calls[-1]
        self.assertIn("updateProjectV2(", last[0])
        self.assertEqual(last[1]["i0"]["shortDescription"], "Synced 2026-12-23 11:00 UTC: 8/8 items. Left out 4: bot 1, register 2, fork-only files 1")

    def test_a_failed_write_is_announced_on_the_project_and_raised(self):
        client = Client(fail_on="addProjectV2ItemById")
        with self.assertRaises(RuntimeError):
            self.run_with(client, project(), True)
        last = client.calls[-1]
        self.assertTrue(last[1]["i0"]["shortDescription"].startswith("SYNC FAILED 2026-12-23 11:00 UTC"))

    def test_dry_run_reads_but_writes_nothing(self):
        client = Client()
        change, done = self.run_with(client, project(), False)
        self.assertIsNone(done)
        self.assertEqual(client.calls, [])
        self.assertEqual(len(change["add_items"]), 8)


if __name__ == "__main__":
    unittest.main()
