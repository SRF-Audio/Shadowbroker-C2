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


def row(**over):
    base = {"kind": "issue", "issue": 1, "fork_prs": [], "upstream_pr": None, "upstream_state": None, "next_owner": "Agent"}
    base.update(over)
    return base


def snapshot(**over):
    base = {
        "issues": {1: {"node_id": "I_1"}, 2: {"node_id": "I_2"}},
        "fork_prs": {10: {"node_id": "P_10", "issues": [], "merged": True, "state": "closed"}, 11: {"node_id": "P_11", "issues": [1], "merged": True, "state": "closed"}},
        "upstream_prs": {813: {"node_id": "UP_813"}, 814: {"node_id": "UP_814"}},
        "upstream_open_issues": {900: {"node_id": "UI_900", "title": "x"}},
    }
    base.update(over)
    return base


def project(items=(), fields=None):
    options = {name: f"o{n}" for n, name in enumerate(sync.OPTIONS)}
    base = {"Upstream": {"id": "F_up", "type": "SINGLE_SELECT", "options": options}, "Last synced": {"id": "F_sync", "type": "TEXT", "options": {}}}
    if fields is not None:
        base = fields
    return {"id": "PRJ", "fields": base, "items": {i["id"]: i for i in items}}


def item(item_id, repo, kind, number, upstream=None):
    return {"id": item_id, "repo": repo, "kind": kind, "number": number, "upstream": upstream, "synced": None}


ROWS = [
    row(issue=1, fork_prs=[11]),
    row(issue=2),
    row(kind="change", issue=None, fork_prs=[10]),
    row(kind="change", issue=None, upstream_pr=813, upstream_state="approved", next_owner="Maintainer"),
    row(kind="change", issue=None, upstream_pr=814, upstream_state="merged", next_owner="None"),
]


class Values(unittest.TestCase):
    def test_upstream_value_follows_the_upstream_pr_state(self):
        self.assertEqual(sync.upstream_value(row(upstream_pr=1, upstream_state="merged")), "Merged")
        self.assertEqual(sync.upstream_value(row(upstream_pr=1, upstream_state="open", next_owner="Maintainer")), "In review")
        self.assertEqual(sync.upstream_value(row(upstream_pr=1, upstream_state="changes requested", next_owner="Agent")), "Needs our update")
        self.assertEqual(sync.upstream_value(row(upstream_pr=1, upstream_state="draft", next_owner="Owner")), "Needs our update")
        self.assertIsNone(sync.upstream_value(row(upstream_pr=1, upstream_state="closed")))

    def test_rows_without_an_upstream_pr_stay_undetermined(self):
        self.assertIsNone(sync.upstream_value(row()))
        self.assertIsNone(sync.upstream_value(row(fork_prs=[5])))


class Plan(unittest.TestCase):
    def test_every_wanted_item_missing_from_the_project_is_added(self):
        change = sync.plan(snapshot(), ROWS, project(), CONFIG, NOW)
        keys = [entry["key"] for entry in change["add_items"]]
        self.assertEqual(
            keys,
            ["o/fork#issue1", "o/fork#issue2", "o/fork#pr10", "u/repo#issue900", "u/repo#pr813", "u/repo#pr814"],
        )

    def test_a_pr_that_closes_an_issue_is_not_added_on_its_own(self):
        change = sync.plan(snapshot(), ROWS, project(), CONFIG, NOW)
        self.assertNotIn("o/fork#pr11", [entry["key"] for entry in change["add_items"]])

    def test_planning_again_after_the_items_exist_adds_nothing(self):
        items = [item("a", "O/Fork", "issue", 1), item("b", "O/Fork", "issue", 2), item("c", "O/Fork", "pr", 10), item("d", "U/Repo", "issue", 900), item("e", "U/Repo", "pr", 813), item("f", "U/Repo", "pr", 814)]
        change = sync.plan(snapshot(), ROWS, project(items), CONFIG, NOW)
        self.assertEqual(change["add_items"], [])
        self.assertEqual([(w["key"], w["to"]) for w in change["set_values"]], [("u/repo#pr813", "In review"), ("u/repo#pr814", "Merged")])

    def test_values_already_correct_are_not_rewritten(self):
        items = [item("e", "U/Repo", "pr", 813, upstream="In review"), item("f", "U/Repo", "pr", 814, upstream="Merged")]
        change = sync.plan(snapshot(), ROWS, project(items), CONFIG, NOW)
        self.assertEqual(change["set_values"], [])

    def test_a_hand_set_value_is_left_alone_when_the_sync_cannot_decide(self):
        items = [item("a", "O/Fork", "issue", 1, upstream="Fork only")]
        change = sync.plan(snapshot(), ROWS, project(items), CONFIG, NOW)
        self.assertEqual([w for w in change["set_values"] if w["key"] == "o/fork#issue1"], [])

    def test_a_known_upstream_state_replaces_a_stale_value(self):
        items = [item("e", "U/Repo", "pr", 813, upstream="Needs our update")]
        change = sync.plan(snapshot(), ROWS, project(items), CONFIG, NOW)
        write = [w for w in change["set_values"] if w["key"] == "u/repo#pr813"][0]
        self.assertEqual((write["from"], write["to"], write["item_id"]), ("Needs our update", "In review", "e"))

    def test_missing_fields_are_created(self):
        change = sync.plan(snapshot(), ROWS, project(fields={}), CONFIG, NOW)
        self.assertEqual([c["name"] for c in change["create_fields"]], ["Upstream", "Last synced"])
        self.assertEqual(change["create_fields"][0]["options"], sync.OPTIONS)

    def test_missing_options_are_a_problem_and_never_edited(self):
        fields = {"Upstream": {"id": "F", "type": "SINGLE_SELECT", "options": {"Merged": "x"}}, "Last synced": {"id": "S", "type": "TEXT", "options": {}}}
        change = sync.plan(snapshot(), ROWS, project(fields=fields), CONFIG, NOW)
        self.assertTrue(change["problems"])
        self.assertEqual(change["set_values"], [])
        self.assertEqual(change["create_fields"], [])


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
            index = int(name[1:])
            payload = variables[f"i{index}"]
            if "contentId" in payload:
                data[name] = {"item": {"id": "item-" + payload["contentId"]}}
            elif "dataType" in payload:
                data[name] = {"projectV2Field": {"id": "new-" + payload["name"], "name": payload["name"], "dataType": payload["dataType"], "options": [{"id": f"n{i}", "name": o["name"]} for i, o in enumerate(payload.get("singleSelectOptions", []))]}}
            else:
                data[name] = {}
        return data


def nosleep(_):
    return None


class Apply(unittest.TestCase):
    def test_apply_creates_fields_adds_items_then_sets_values_and_stamps(self):
        client = Client()
        proj = project(fields={})
        change = sync.plan(snapshot(), ROWS, proj, CONFIG, NOW)
        done = sync.apply(client, proj, change, sleep=nosleep)
        self.assertEqual(done["created"], ["Upstream", "Last synced"])
        self.assertEqual(done["added"], 6)
        self.assertEqual(done["set"], 2)
        kinds = [query.split("{", 1)[1].split(":")[1].split("(")[0] for query, _ in client.calls]
        self.assertEqual(kinds, ["createProjectV2Field", "createProjectV2Field", "addProjectV2ItemById", "updateProjectV2ItemFieldValue"])
        values = client.calls[-1][1]
        self.assertEqual(len(values), 4)
        self.assertEqual(values["i1"]["value"], {"text": "2026-12-23 11:00 UTC"})

    def test_batches_hold_at_most_twenty_mutations(self):
        client = Client()
        sync.mutate(client, "addProjectV2ItemById", "AddProjectV2ItemByIdInput", "item{id}", [{"projectId": "p", "contentId": str(n)} for n in range(45)], sleep=nosleep)
        self.assertEqual([len(variables) for _, variables in client.calls], [20, 20, 5])

    def test_a_problem_stops_before_any_write(self):
        client = Client()
        fields = {"Upstream": {"id": "F", "type": "SINGLE_SELECT", "options": {}}, "Last synced": {"id": "S", "type": "TEXT", "options": {}}}
        proj = project(fields=fields)
        change = sync.plan(snapshot(), ROWS, proj, CONFIG, NOW)
        with self.assertRaises(RuntimeError):
            sync.apply(client, proj, change, sleep=nosleep)
        self.assertEqual(client.calls, [])

    def test_a_failed_write_is_announced_on_the_project_and_raised(self):
        client = Client(fail_on="addProjectV2ItemById")
        proj = project()
        original = sync.read_project
        sync.read_project = lambda c, login, number: proj
        try:
            with self.assertRaises(RuntimeError):
                sync.run(client, snapshot(), ROWS, CONFIG, NOW, True, sleep=nosleep)
        finally:
            sync.read_project = original
        last = client.calls[-1]
        self.assertIn("updateProjectV2(", last[0])
        self.assertTrue(last[1]["i0"]["shortDescription"].startswith("SYNC FAILED 2026-12-23 11:00 UTC"))

    def test_dry_run_reads_but_writes_nothing(self):
        client = Client()
        proj = project()
        original = sync.read_project
        sync.read_project = lambda c, login, number: proj
        try:
            change, done = sync.run(client, snapshot(), ROWS, CONFIG, NOW, False, sleep=nosleep)
        finally:
            sync.read_project = original
        self.assertIsNone(done)
        self.assertEqual(client.calls, [])
        self.assertEqual(len(change["add_items"]), 6)


if __name__ == "__main__":
    unittest.main()
